from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1])
source = (root / "src/odb/source-loose.c").read_text()
start = source.index("static enum unpack_loose_header_result read_loose_header(")
opening = source.index("{", start)
position = opening + 1
depth = 1
while depth:
    depth += (source[position] == "{") - (source[position] == "}")
    position += 1

prelude = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <zlib.h>
typedef z_stream git_zstream;
enum unpack_loose_header_result { ULHR_OK, ULHR_BAD, ULHR_TOO_LONG };
static const unsigned char *data;
static size_t data_len, data_pos, max_read;
static int fail_read, reads;
static ssize_t xread(int fd, void *buf, size_t count)
{
    (void)fd;
    ++reads;
    if (fail_read) return -1;
    if (count > max_read) count=max_read;
    if (count > data_len-data_pos) count=data_len-data_pos;
    memcpy(buf,data+data_pos,count);
    data_pos+=count;
    return count;
}
static void git_inflate_init(git_zstream *s) { assert(inflateInit(s)==Z_OK); }
static int git_inflate(git_zstream *s,int mode) { return inflate(s,mode); }
static void obj_read_unlock(void) {}
static void obj_read_lock(void) {}
"""

tests = r"""
static enum unpack_loose_header_result run(const unsigned char *p, size_t n,
    size_t read_limit, char *hdr)
{
    git_zstream stream;
    unsigned char input[1024];
    enum unpack_loose_header_result result;
    data=p; data_len=n; data_pos=0; max_read=read_limit; reads=0;
    result=read_loose_header(0,&stream,hdr,32,input,sizeof(input));
    assert(inflateEnd(&stream)==Z_OK);
    return result;
}
int main(void)
{
    unsigned char compressed[8192], plain[4096];
    unsigned long n=sizeof(compressed);
    unsigned long checksum;
    size_t i, at;
    char hdr[32];
    memset(plain,'x',sizeof(plain));
    memcpy(plain,"blob 4086",10);
    plain[9]=0;
    assert(compress(compressed,&n,plain,sizeof(plain))==Z_OK);
    assert(run(compressed,n,1024,hdr)==ULHR_OK && !strcmp(hdr,"blob 4086"));
    assert(run(compressed,n,1,hdr)==ULHR_OK && !strcmp(hdr,"blob 4086"));
    assert(run(compressed,1,1024,hdr)==ULHR_BAD);
    compressed[0]=0;
    assert(run(compressed,n,1024,hdr)==ULHR_BAD);
    memset(plain,'a',64); plain[64]=0; n=sizeof(compressed);
    assert(compress(compressed,&n,plain,65)==Z_OK);
    assert(run(compressed,n,1024,hdr)==ULHR_TOO_LONG);
    at=0; compressed[at++]=0x78; compressed[at++]=0x01;
    for (i=0;i<300;++i) {
        compressed[at++]=0; compressed[at++]=0; compressed[at++]=0;
        compressed[at++]=0xff; compressed[at++]=0xff;
    }
    compressed[at++]=1; compressed[at++]=7; compressed[at++]=0;
    compressed[at++]=0xf8; compressed[at++]=0xff;
    memcpy(compressed+at,"blob 0",7); at+=7;
    checksum=adler32(0L,Z_NULL,0);
    checksum=adler32(checksum,(const Bytef *)"blob 0",7);
    compressed[at++]=(unsigned char)(checksum>>24);
    compressed[at++]=(unsigned char)(checksum>>16);
    compressed[at++]=(unsigned char)(checksum>>8);
    compressed[at++]=(unsigned char)checksum;
    assert(run(compressed,at,1024,hdr)==ULHR_OK && reads==2);
    assert(!strcmp(hdr,"blob 0"));
    fail_read=1;
    assert(run(compressed,n,1024,hdr)==ULHR_BAD);
    puts("Bounded loose-object header reads, partial reads and errors: PASS");
    return 0;
}
"""

harness = output / "amiga-loose-header-harness.c"
executable = output / "amiga-loose-header-harness"
harness.write_text(prelude + source[start:position] + tests)
subprocess.run(
    ["gcc", "-std=c99", "-Wall", "-Wextra", "-Werror", str(harness),
     "-lz", "-o", str(executable)], check=True
)
subprocess.run([str(executable)], check=True)
