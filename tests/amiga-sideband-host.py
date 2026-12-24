from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1])
source = (root / "src/pkt-line.c").read_text()
start = source.index("int recv_sideband(")
opening = source.index("{", start)
position = opening + 1
depth = 1
while depth:
    depth += (source[position] == "{") - (source[position] == "}")
    position += 1

prelude = r"""
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define LARGE_PACKET_MAX 65520
#define PACKET_READ_GENTLE_ON_EOF 1
#define STRBUF_INIT { 0, NULL }
struct strbuf { unsigned long len; char *buf; };
enum sideband_type { SIDEBAND_PRIMARY, SIDEBAND_FLUSH, SIDEBAND_PROTOCOL_ERROR };
char packet_buffer[LARGE_PACKET_MAX];
static unsigned long written;
static int phase, failure;
static int packet_read_with_status(int fd, void *src, void *src_len,
    char *buf, unsigned size, int *len, int options)
{
    (void)fd; (void)src; (void)src_len; (void)options;
    assert(size==LARGE_PACKET_MAX);
#if defined(__AMIGA__) && defined(NO_PTHREADS)
    assert(buf==packet_buffer);
#endif
    if (phase++==0) {
        *len=65519; buf[0]=1; memset(buf+1,0x5a,*len-1); buf[*len]=0;
        return 0;
    }
    *len=0;
    return failure ? -1 : 1;
}
static int demultiplex_sideband(const char *me,int status,char *buf,int len,
    int fatal,struct strbuf *scratch,enum sideband_type *type)
{
    (void)me; (void)buf; (void)fatal; (void)scratch;
    if (len) *type=SIDEBAND_PRIMARY;
    else *type=status<0 ? SIDEBAND_PROTOCOL_ERROR : SIDEBAND_FLUSH;
    return 1;
}
static void write_or_die(int fd,const void *data,unsigned long length)
{
    const unsigned char *p=data;
    unsigned long i;
    assert(fd==5);
    for (i=0;i<length;++i) assert(p[i]==0x5a);
    written+=length;
}
#define BUG(...) abort()
"""
tests = r"""
int main(void)
{
    assert(recv_sideband("test",3,5)==SIDEBAND_FLUSH && written==65518);
    phase=0; failure=1; written=0;
    assert(recv_sideband("test",3,5)==SIDEBAND_PROTOCOL_ERROR && written==65518);
    puts("Sideband maximum payload and error handling: PASS");
    return 0;
}
"""

src = output / "amiga-sideband-harness.c"
src.write_text(prelude + source[start:position] + tests)
stack_sizes = {}
for name, flags in (
    ("amiga", ["-D__AMIGA__", "-DNO_PTHREADS"]),
    ("generic", []),
):
    executable = output / ("amiga-sideband-" + name)
    subprocess.run(
        ["gcc", "-std=c99", "-O0", "-Wall", "-Wextra", "-Werror",
         "-fstack-usage", *flags, str(src), "-o", str(executable)], check=True
    )
    subprocess.run([str(executable)], check=True)
    usage = executable.with_name(
        executable.name + "-amiga-sideband-harness.su"
    ).read_text()
    match = re.search(r"\brecv_sideband\t(\d+)\t", usage)
    if not match:
        raise RuntimeError("recv_sideband stack usage missing")
    stack_sizes[name] = int(match.group(1))

assert stack_sizes["generic"] - stack_sizes["amiga"] >= 65000
print("Sideband host stack reduction: %d bytes" %
      (stack_sizes["generic"] - stack_sizes["amiga"]))
