from pathlib import Path
import os
import subprocess
import sys
import tempfile

git = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()

with tempfile.TemporaryDirectory(prefix="git-window-test-", dir=work) as directory:
    root = Path(directory)
    repo = root / "repo"
    repo.mkdir()
    empty_template = root / "template"
    empty_template.mkdir()
    env = os.environ.copy()
    env.update(HOME=str(root), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")

    def run(*args, data=None):
        return subprocess.run(
            [str(git), "-C", str(repo), *args], input=data, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=env, check=True
        ).stdout

    run("init", "--quiet", "--template=" + str(empty_template))

    def put(content):
        return run("hash-object", "-w", "--stdin", data=content).strip()

    def delta_count(objects, limit, label):
        pack = root / (label + ".pack")
        index = root / (label + ".idx")
        pack.write_bytes(run(
            "-c", "pack.windowMemory=" + limit, "pack-objects", "--stdout",
            "--no-reuse-delta", "--no-reuse-object", "--window=10", "--depth=10",
            data=b"\n".join(objects) + b"\n"
        ))
        run("index-pack", "-o", str(index), str(pack))
        lines = run("verify-pack", "-v", str(index)).splitlines()
        return sum(len(line.split()) >= 7 and line.split()[0] in objects for line in lines)

    base = os.urandom(65536)
    equal_size = bytes([base[0] ^ 1]) + base[1:]
    bigger = equal_size + b"x"
    base_oid, equal_oid, bigger_oid = map(put, (base, equal_size, bigger))
    assert run("cat-file", "-s", base_oid.decode()).strip() == b"65536"
    assert run("cat-file", "blob", equal_oid.decode()) == equal_size
    assert delta_count((base_oid, equal_oid), "128k", "at-limit") == 1
    assert delta_count((base_oid, bigger_oid), "128k", "above-limit") == 0
    assert delta_count((base_oid, bigger_oid), "0", "unlimited") == 1
    print("Loose metadata/content and delta budget boundary/unlimited: PASS")
