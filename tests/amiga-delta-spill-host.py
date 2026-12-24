import hashlib
import os
from pathlib import Path
import random
import resource
import signal
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

git = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()


def oid(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).digest()


def varint(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def pack_header(kind, size):
    out = bytearray([(kind << 4) | (size & 15)])
    size >>= 4
    while size:
        out[-1] |= 128
        out.append(size & 127)
        size >>= 7
    return bytes(out)


def ofs_distance(distance):
    out = bytearray([distance & 127])
    while distance >> 7:
        distance = (distance >> 7) - 1
        out.append(128 | (distance & 127))
    return bytes(reversed(out))


def copy(offset, size):
    op = 128
    data = bytearray()
    for i in range(4):
        byte = (offset >> (8 * i)) & 255
        if byte:
            op |= 1 << i
            data.append(byte)
    for i in range(3):
        byte = (size >> (8 * i)) & 255
        if byte:
            op |= 1 << (i + 4)
            data.append(byte)
    return bytes([op]) + data


with tempfile.TemporaryDirectory(prefix="delta-spill-", dir=work) as directory:
    root = Path(directory)
    temp = root / "temp"
    temp.mkdir()
    template = root / "template"
    template.mkdir()
    env = os.environ.copy()
    env.update(HOME=str(root), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, TMPDIR=str(temp),
               GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
               GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid")
    exec_path = root / "git-exec"
    exec_path.mkdir()
    for name in ("git", "git-pack-objects", "git-prune-packed"):
        (exec_path / name).symlink_to(git)
    env["GIT_EXEC_PATH"] = str(exec_path)
    env["PATH"] = str(exec_path) + os.pathsep + env["PATH"]

    def run(repo, *args, data=None, environment=env, ok=True):
        result = subprocess.run([str(git), "-C", str(repo), *args], input=data,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=environment)
        if ok and result.returncode:
            raise AssertionError((args, result.returncode, result.stderr))
        return result

    def run_bare(repo, *args, data=None, environment=env, ok=True):
        result = subprocess.run([str(git), "--git-dir=" + str(repo), *args],
                                input=data, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, env=environment)
        if ok and result.returncode:
            raise AssertionError((args, result.returncode, result.stderr))
        return result

    base = random.Random(23).randbytes(384 * 1024)
    first = base[:131072] + b"literal" + base[131072:]
    second = first[70000:240000] + b"insert" + first[:50000]
    small = second[:100]
    delta1 = (varint(len(base)) + varint(len(first)) + copy(0, 131072) +
              b"\x07literal" + copy(131072, len(base) - 131072))
    delta2 = (varint(len(first)) + varint(len(second)) + copy(70000, 170000) +
              b"\x06insert" + copy(0, 50000))
    delta3 = varint(len(second)) + varint(len(small)) + copy(0, len(small))
    tiny_base = b"tiny" * 100
    tiny = tiny_base + b"!"
    delta4 = varint(len(tiny_base)) + varint(len(tiny)) + copy(0, len(tiny_base)) + b"\x01!"

    for first_kind in (6, 7):
        repo = root / str(first_kind)
        repo.mkdir()
        run(repo, "init", "--quiet", "--template=" + str(template))
        packed = bytearray(b"PACK" + struct.pack(">II", 2, 6))
        offsets = []
        zlib_ranges = []

        def append(kind, data, base_index=None):
            offsets.append(len(packed))
            packed.extend(pack_header(kind, len(data)))
            if kind == 6:
                packed.extend(ofs_distance(offsets[-1] - offsets[base_index]))
            elif kind == 7:
                packed.extend(oid((base, first, second)[base_index]))
            start = len(packed)
            compressed = zlib.compress(data, 0)
            packed.extend(compressed)
            zlib_ranges.append((start, len(compressed)))

        append(3, base)
        append(first_kind, delta1, 0)
        append(7 if first_kind == 6 else 6, delta2, 1)
        append(6, delta3, 2)
        append(3, tiny_base)
        append(6, delta4, 4)
        packed.extend(hashlib.sha1(packed).digest())
        packdir = repo / ".git" / "objects" / "pack"
        pack = packdir / ("pack-" + packed[-20:].hex() + ".pack")
        pack.write_bytes(packed)
        run(repo, "index-pack", str(pack))
        index = pack.with_suffix(".idx")

        for data in (first, second, small):
            actual = run(repo, "cat-file", "blob", oid(data).hex()).stdout
            assert actual == data
            assert not list(temp.iterdir())

        missing = dict(env)
        del missing["TMPDIR"]
        repo_tmp = repo / ".git" / "tmp"
        assert not repo_tmp.exists()
        assert run(repo, "-c", "core.deltaBaseCacheLimit=1k",
                   "cat-file", "--filters", "--path=sample", oid(base).hex(),
                   environment=missing).stdout == base
        assert run(repo, "cat-file", "blob", oid(first).hex(),
                   environment=missing).stdout == first
        assert repo_tmp.is_dir() and not list(repo_tmp.iterdir())
        assert not list(temp.iterdir())
        assert run(repo, "cat-file", "blob", oid(tiny).hex(),
                   environment=missing).stdout == tiny
        assert run(repo, "-c", "core.deltaBaseCacheLimit=1m",
                   "cat-file", "blob", oid(first).hex(),
                   environment=missing).stdout == first
        assert run(repo, "cat-file", "--filters", "--path=sample",
                   oid(small).hex(), environment=missing).stdout == small
        assert not list(repo_tmp.iterdir()) and not list(temp.iterdir())
        assert run(repo, "cat-file", "--filters", "--path=sample",
                   oid(small).hex()).stdout == small
        assert not list(temp.iterdir())

        invalid = dict(env, TMPDIR=str(root / "missing"))
        result = run(repo, "cat-file", "blob", oid(first).hex(),
                     environment=invalid, ok=False)
        assert result.returncode and b"temporary file" in result.stderr
        assert not result.stdout and not list(temp.iterdir())

        blocked_repo = root / ("blocked-gitdir-" + str(first_kind))
        shutil.copytree(repo, blocked_repo)
        blocked_tmp = blocked_repo / ".git" / "tmp"
        shutil.rmtree(blocked_tmp)
        blocked_tmp.write_text("not a directory")
        assert run(blocked_repo, "-c", "core.deltaBaseCacheLimit=1k",
                   "cat-file", "blob", oid(first).hex(),
                   environment=env).stdout == first
        assert blocked_tmp.is_file() and not list(temp.iterdir())

        def limit_file_size():
            resource.setrlimit(resource.RLIMIT_FSIZE, (131072, 131072))
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)

        result = subprocess.run([str(git), "-C", str(repo), "cat-file", "blob",
                                 oid(first).hex()], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, env=env,
                                preexec_fn=limit_file_size, restore_signals=False)
        assert result.returncode and b"cannot write packed delta base" in result.stderr
        assert not result.stdout and not list(temp.iterdir())

        result = run(repo, "pack-objects", "--stdout", "--window=0",
                     "--no-reuse-delta", "--no-reuse-object",
                     data=b"\n".join(oid(x).hex().encode() for x in
                                     (base, first, second)) + b"\n")
        rebuilt = root / ("rebuilt-" + str(first_kind) + ".pack")
        rebuilt.write_bytes(result.stdout)
        run(repo, "index-pack", str(rebuilt))
        assert not list(temp.iterdir())
        result = run(repo, "pack-objects", "--stdout", "--window=0",
                     "--no-reuse-delta", "--no-reuse-object",
                     data=oid(first).hex().encode() + b"\n",
                     environment=missing)
        fallback_pack = root / ("fallback-" + str(first_kind) + ".pack")
        fallback_pack.write_bytes(result.stdout)
        run(repo, "index-pack", str(fallback_pack))
        assert not list(repo_tmp.iterdir()) and not list(temp.iterdir())
        result = run(repo, "pack-objects", "--stdout", "--window=0",
                     "--no-reuse-delta", "--no-reuse-object",
                     data=oid(small).hex().encode() + b"\n",
                     environment=missing)
        assert result.stdout.startswith(b"PACK")
        assert not list(repo_tmp.iterdir()) and not list(temp.iterdir())
        sibling = bytes([small[0] ^ 1]) + small[1:]
        sibling_oid = run(repo, "hash-object", "-w", "--stdin", data=sibling).stdout.strip()
        result = run(repo, "pack-objects", "--stdout", "--window=10", "--depth=10",
                     "--no-reuse-delta", "--no-reuse-object",
                     data=oid(small).hex().encode() + b"\n" + sibling_oid + b"\n",
                     environment=missing)
        assert result.stdout.startswith(b"PACK")
        assert not list(repo_tmp.iterdir()) and not list(temp.iterdir())

        def check_corrupt(label, corrupt, target):
            bad = root / ("corrupt-" + str(first_kind) + "-" + label)
            shutil.copytree(repo, bad)
            bad_pack = bad / pack.relative_to(repo)
            bad_index = bad / index.relative_to(repo)
            corrupt[-20:] = hashlib.sha1(corrupt[:-20]).digest()
            bad_pack.write_bytes(corrupt)
            idx = bytearray(bad_index.read_bytes())
            idx[-40:-20] = corrupt[-20:]
            idx[-20:] = hashlib.sha1(idx[:-20]).digest()
            bad_index.chmod(0o600)
            bad_index.write_bytes(idx)
            result = run(bad, "cat-file", "blob", oid(target).hex(), ok=False)
            assert result.returncode and b"invalid packed delta" in result.stderr, result.stderr
            assert not result.stdout and not list(temp.iterdir())

        for label in ("opcode", "source-size", "copy-range"):
            corrupt = bytearray(packed)
            start, length = zlib_ranges[1]
            changed = bytearray(delta1)
            op = len(varint(len(base))) + len(varint(len(first)))
            if label == "opcode":
                changed[op] = 0
            elif label == "source-size":
                changed[0] ^= 1
            else:
                changed[op + 1] = 255
            replacement = zlib.compress(changed, 0)
            assert len(replacement) == length
            corrupt[start:start + length] = replacement
            check_corrupt(label, corrupt, first)

        corrupt = bytearray(packed)
        start, length = zlib_ranges[1]
        corrupt[start + length - 1] ^= 1
        check_corrupt("zlib", corrupt, first)

        corrupt = bytearray(packed)
        ref_index = 2 if first_kind == 6 else 1
        ref_delta = delta2 if ref_index == 2 else delta1
        ref_target = second if ref_index == 2 else first
        ref_pos = offsets[ref_index] + len(pack_header(7, len(ref_delta)))
        corrupt[ref_pos:ref_pos + 20] = oid(ref_target)
        check_corrupt("cycle", corrupt, ref_target)

        tree = run(repo, "mktree",
                   data=(b"100644 blob " + oid(first).hex().encode() + b"\tlarge\n" +
                         b"100644 blob " + oid(small).hex().encode() + b"\tsmall\n")).stdout.strip()
        commit = run(repo, "commit-tree", tree.decode(), data=b"test\n").stdout.strip()
        run(repo, "update-ref", "refs/heads/main", commit.decode())

        bare_repo = root / ("bare-" + str(first_kind))
        bare_repo.mkdir()
        run(bare_repo, "init", "--bare", "--quiet")
        bare_packdir = bare_repo / "objects" / "pack"
        shutil.copy2(pack, bare_packdir / pack.name)
        shutil.copy2(index, bare_packdir / index.name)
        assert run_bare(bare_repo, "cat-file", "blob", oid(first).hex(),
                        environment=missing).stdout == first
        bare_tmp = bare_repo / "tmp"
        assert bare_tmp.is_dir() and not list(bare_tmp.iterdir())

        run(repo, "repack", "-a", "-f", "-d",
            environment=dict(missing, GIT_TRACE="1"))
        assert not list(repo_tmp.iterdir()) and not list(temp.iterdir())
        for data in (first, small):
            assert run(repo, "cat-file", "blob", oid(data).hex()).stdout == data
        assert not list(temp.iterdir())

    large_repo = root / "large"
    large_repo.mkdir()
    run(large_repo, "init", "--quiet", "--template=" + str(template))
    large_base = bytes(range(256)) * 65536
    large_target = large_base[:-1] + b"!"
    large_delta = (varint(len(large_base)) + varint(len(large_target)) +
                   copy(0, len(large_base) - 1) + b"\x01!")
    large_pack = bytearray(b"PACK" + struct.pack(">II", 2, 2))
    base_offset = len(large_pack)
    large_pack.extend(pack_header(3, len(large_base)))
    large_pack.extend(zlib.compress(large_base, 1))
    delta_offset = len(large_pack)
    large_pack.extend(pack_header(6, len(large_delta)))
    large_pack.extend(ofs_distance(delta_offset - base_offset))
    large_pack.extend(zlib.compress(large_delta))
    large_pack.extend(hashlib.sha1(large_pack).digest())
    packdir = large_repo / ".git" / "objects" / "pack"
    pack = packdir / ("pack-" + large_pack[-20:].hex() + ".pack")
    pack.write_bytes(large_pack)
    run(large_repo, "index-pack", str(pack))

    def limit_memory(limit):
        def set_limit():
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        return set_limit

    process = subprocess.Popen([str(git), "-C", str(large_repo), "cat-file", "blob",
                                oid(large_target).hex()], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, env=env,
                               preexec_fn=limit_memory(30 * 1024 * 1024))
    digest = hashlib.sha1(b"blob " + str(len(large_target)).encode() + b"\0")
    while True:
        chunk = process.stdout.read(65536)
        if not chunk:
            break
        digest.update(chunk)
    stderr = process.stderr.read()
    assert process.wait() == 0, stderr
    assert digest.digest() == oid(large_target)
    assert not list(temp.iterdir())
    process = subprocess.Popen([str(git), "-C", str(large_repo), "cat-file",
                                "--filters", "--path=sample", oid(large_target).hex()],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=env, preexec_fn=limit_memory(64 * 1024 * 1024))
    digest = hashlib.sha1(b"blob " + str(len(large_target)).encode() + b"\0")
    while True:
        chunk = process.stdout.read(65536)
        if not chunk:
            break
        digest.update(chunk)
    stderr = process.stderr.read()
    assert process.wait() == 0, stderr
    assert digest.digest() == oid(large_target)
    assert not list(temp.iterdir())
    print("OFS/REF chains, error cleanup, 16 MiB stream under 30 MiB and filtered read under 64 MiB: PASS")
