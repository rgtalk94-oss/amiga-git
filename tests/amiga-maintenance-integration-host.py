from pathlib import Path
import os
import subprocess
import sys
import tempfile

git = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()

with tempfile.TemporaryDirectory(prefix="git-maintenance-", dir=work) as directory:
    root = Path(directory)
    repo = root / "repo"
    template = root / "template"
    repo.mkdir()
    template.mkdir()
    env = os.environ.copy()
    env.update(HOME=str(root), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")

    def run(*args):
        return subprocess.run(
            [str(git), "-C", str(repo), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
        )

    assert run("init", "--quiet", "--template=" + str(template)).returncode == 0
    (repo / ".git/objects/17").write_text("not a directory")
    cases = (
        (("gc", "--auto", "--no-detach"), 1),
        (("maintenance", "is-needed", "--auto", "--task=gc"), 128),
        (("maintenance", "is-needed", "--auto", "--task=geometric-repack"), 128),
        (("maintenance", "run", "--auto", "--task=gc", "--no-detach"), 1),
    )
    for args, expected in cases:
        result = run("-c", "gc.auto=1", *args)
        assert result.returncode == expected, (args, result.returncode, result.stderr)
        assert "objects/17" in result.stderr, (args, result.stderr)
    assert run("-c", "gc.auto=0", "gc", "--auto", "--no-detach").returncode == 0
    (repo / ".git/objects/17").unlink()
    assert run("-c", "gc.auto=1", "gc", "--auto", "--no-detach").returncode == 0
    assert run("-c", "gc.auto=1", "maintenance", "is-needed",
               "--auto", "--task=gc").returncode == 1
    print("Maintenance command errors and disabled threshold: PASS")
