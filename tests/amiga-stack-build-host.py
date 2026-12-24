from pathlib import Path
import os
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1])

with tempfile.TemporaryDirectory(prefix="git-stack-build-", dir=output) as temp:
    directory = Path(temp)
    docker = directory / "docker"
    trace = directory / "docker-args"
    docker.write_text("""#!/bin/sh
if [ "$1" = image ]; then exit 0; fi
case " $* " in
    *" --entrypoint m68k-amigaos-gcc "*) echo "gcc 16.2"; exit 0 ;;
esac
printf '%s\\n' "$@" >"$DOCKER_TRACE"
""")
    docker.chmod(0o755)
    env = os.environ.copy()
    env.update(PATH=str(directory) + os.pathsep + env["PATH"],
               DOCKER_TRACE=str(trace), GIT_AMIGA_DATE="23.12.2026")

    def run(value):
        current = env.copy()
        current["GIT_AMIGA_STACK_USAGE"] = value
        return subprocess.run(
            ["sh", str(root / "compile.sh")], env=current, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

    for value, expected in (("0", ""), ("1", "-fstack-usage")):
        result = run(value)
        assert result.returncode == 0, result.stderr
        args = trace.read_text().splitlines()
        assert "GIT_AMIGA_STACK_FLAGS=" + expected in args
        assert any("$GIT_AMIGA_STACK_FLAGS" in arg for arg in args)
    trace.unlink()
    result = run("invalid")
    assert result.returncode == 2 and "GIT_AMIGA_STACK_USAGE" in result.stderr
    assert not trace.exists()
    print("Stack-report build option, default and invalid value: PASS")
