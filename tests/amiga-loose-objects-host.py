from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1])
source = (root / "src/odb/source-loose.c").read_text()


def extract(signature):
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 1
    position = opening + 1
    while depth:
        depth += (source[position] == "{") - (source[position] == "}")
        position += 1
    return source[start:position]


prelude = r"""
#include <assert.h>
#include <dirent.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define __AMIGA__ 1
#define UNUSED __attribute__((unused))
#define STRBUF_INIT { 0 }
#define bitsizeof(x) (sizeof(x)*8)
#define ALLOC_ARRAY(p,n) ((p)=malloc(sizeof(*(p))*(n)))
#define BUG(msg) abort()
#define ODB_COUNT_OBJECTS_APPROXIMATE 1
struct object_id { unsigned char hash[20]; };
struct oidtree { int count; };
struct hash_algo { unsigned hexsz; };
struct repository { struct hash_algo *hash_algo; };
struct object_database { struct repository *repo; };
struct odb_source { struct object_database *odb; const char *path; };
struct odb_source_loose {
    struct odb_source base;
    struct oidtree *cache;
    uint32_t subdir_seen[8];
};
struct strbuf { int unused; };
struct object_info { int unused; };
struct odb_for_each_object_options { int unused; };
enum odb_count_objects_flags { APPROX=1 };
static int fake_scan_error, fake_missing, fake_open, fake_entry, fake_read_error;
static void oidtree_insert(struct oidtree *t,const struct object_id *o,void *d)
{ (void)o; (void)d; ++t->count; }
static void oidtree_init(struct oidtree *t) { t->count=0; }
static void oidtree_clear(struct oidtree *t) { t->count=0; }
static int oidtree_contains(struct oidtree *t,const struct object_id *o)
{ (void)o; return t->count!=0; }
static void strbuf_addstr(struct strbuf *b,const char *s) { (void)b; (void)s; }
static void strbuf_release(struct strbuf *b) { (void)b; }
static int for_each_file_in_obj_subdir(int subdir,struct strbuf *b,
    const struct hash_algo *h,int (*cb)(const struct object_id *,const char *,void *),
    void *x,void *y,void *data)
{
    struct object_id oid={{0}};
    (void)b; (void)h; (void)x; (void)y; oid.hash[0]=(unsigned char)subdir;
    cb(&oid,"test",data);
    return fake_scan_error ? -1 : 0;
}
static struct odb_source_loose *odb_source_loose_downcast(struct odb_source *s)
{ return (struct odb_source_loose *)s; }
static char *xstrfmt(const char *fmt,const char *path)
{ char *p=malloc(256); snprintf(p,256,fmt,path); return p; }
static DIR *test_opendir(const char *p) { (void)p; return fake_open ? (DIR *)1 : NULL; }
static struct dirent *test_readdir(DIR *d)
{
    static struct dirent entry;
    (void)d;
    if (fake_entry) {
        fake_entry=0; memset(entry.d_name,'a',38); entry.d_name[38]='\0';
        return &entry;
    }
    if (fake_read_error) errno=EIO;
    return NULL;
}
static int test_closedir(DIR *d) { (void)d; return 0; }
#define opendir test_opendir
#define readdir test_readdir
#define closedir test_closedir
static int amiga_path_is_missing(const char *p) { (void)p; return fake_missing; }
static int error_errno(const char *fmt,const char *p) { (void)fmt; (void)p; return -1; }
static int count_loose_object(const struct object_id *o,struct object_info *i,void *v)
{ (void)o; (void)i; (void)v; return 0; }
static int odb_source_for_each_object(struct odb_source *s,void *a,
 int (*f)(const struct object_id *,struct object_info *,void *),void *b,
 const struct odb_for_each_object_options *c)
{ (void)s; (void)a; (void)f; (void)b; (void)c; return 0; }
"""

tests = r"""
int main(void)
{
    struct hash_algo hash={40};
    struct repository repo={&hash};
    struct object_database odb={&repo};
    struct odb_source_loose loose;
    struct object_id oid={{0}};
    unsigned long count=77;
    memset(&loose,0,sizeof(loose)); loose.base.odb=&odb; loose.base.path="objects";
    oid.hash[0]=23; loose.subdir_seen[0]=1;
    fake_scan_error=1;
    assert(quick_has_loose(&loose,&oid)==-1);
    assert(loose.subdir_seen[0]==0 && loose.cache->count==0);
    fake_scan_error=0;
    assert(quick_has_loose(&loose,&oid)==1);
    assert((loose.subdir_seen[0] & (1UL<<23))!=0);
    fake_missing=1; errno=EACCES;
    assert(odb_source_loose_count_objects(&loose.base,APPROX,&count)==0 && count==0);
    fake_missing=0; errno=0;
    assert(odb_source_loose_count_objects(&loose.base,APPROX,&count)==-1 && errno==EIO);
    fake_open=1; fake_entry=1; fake_read_error=1;
    assert(odb_source_loose_count_objects(&loose.base,APPROX,&count)==-1 && errno==EIO);
    fake_entry=1; fake_read_error=0;
    assert(odb_source_loose_count_objects(&loose.base,APPROX,&count)==0 && count==256);
    free(loose.cache);
    puts("Amiga loose-object errors and cache retry: PASS");
    return 0;
}
"""

parts = [prelude]
for signature in (
    "static int append_loose_object(",
    "static struct oidtree *odb_source_loose_cache(",
    "static int quick_has_loose(",
    "static int odb_source_loose_count_objects(",
):
    parts.append(extract(signature))
parts.append(tests)
harness = output / "amiga-loose-objects-harness.c"
executable = output / "amiga-loose-objects-harness"
harness.write_text("\n".join(parts))
subprocess.run(
    ["gcc", "-std=c99", "-Wall", "-Wextra", "-Werror",
     str(harness), "-o", str(executable)], check=True
)
subprocess.run([str(executable)], check=True)

object_source = (root / "src/object-file.c").read_text()
signature = "int for_each_file_in_obj_subdir("
start = object_source.index(signature)
opening = object_source.index("{", start)
depth = 1
position = opening + 1
while depth:
    depth += (object_source[position] == "{") - (object_source[position] == "}")
    position += 1

scan_prelude = r"""
#include <assert.h>
#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define GIT_MAX_RAWSZ 32
#define BUG(...) abort()
#define _(msg) (msg)
struct strbuf { size_t len; char *buf; };
struct git_hash_algo { unsigned hexsz, rawsz; };
struct object_id { unsigned char hash[32]; };
typedef int (*each_loose_object_fn)(const struct object_id *,const char *,void *);
typedef int (*each_loose_cruft_fn)(const char *,const char *,void *);
typedef int (*each_loose_subdir_fn)(unsigned,const char *,void *);
static int pending_entry, read_error, visits;
static char error_path[256];
static void strbuf_add(struct strbuf *b,const void *s,size_t n)
{ memcpy(b->buf+b->len,s,n); b->len+=n; b->buf[b->len]=0; }
static void strbuf_addch(struct strbuf *b,int c)
{ char ch=(char)c; strbuf_add(b,&ch,1); }
static void strbuf_complete(struct strbuf *b,int c)
{ if (b->len && b->buf[b->len-1]!=c) strbuf_addch(b,c); }
static void strbuf_addf(struct strbuf *b,const char *fmt,unsigned n)
{ int size=sprintf(b->buf+b->len,fmt,n); b->len+=(size_t)size; }
static void strbuf_setlen(struct strbuf *b,size_t n) { b->len=n; b->buf[n]=0; }
static DIR *test_open(const char *p) { (void)p; return (DIR *)1; }
static int test_close(DIR *d) { (void)d; return 0; }
#define opendir test_open
#define closedir test_close
static struct dirent *readdir_skip_dot_and_dotdot(DIR *d)
{
    static struct dirent entry;
    (void)d;
    if (pending_entry) {
        pending_entry=0; memset(entry.d_name,'a',38); entry.d_name[38]=0;
        return &entry;
    }
    if (read_error) errno=EIO;
    return NULL;
}
static int hex_to_bytes(unsigned char *dst,const char *s,size_t n)
{ (void)s; memset(dst,0,n); return 0; }
static void oid_set_algo(struct object_id *o,const struct git_hash_algo *a)
{ (void)o; (void)a; }
static int error_errno(const char *fmt,const char *p)
{ (void)fmt; strcpy(error_path,p); return -1; }
static int visit(const struct object_id *o,const char *p,void *data)
{ (void)o; (void)p; (void)data; ++visits; errno=EACCES; return 0; }
"""
scan_tests = r"""
int main(void)
{
    char storage[256]="objects";
    struct strbuf path={7,storage};
    struct git_hash_algo hash={40,20};
    pending_entry=1; read_error=1;
    assert(for_each_file_in_obj_subdir(23,&path,&hash,visit,NULL,NULL,NULL)==-1);
    assert(visits==1 && !strcmp(error_path,"objects/17") && !strcmp(storage,"objects"));
    pending_entry=1; read_error=0;
    assert(for_each_file_in_obj_subdir(23,&path,&hash,visit,NULL,NULL,NULL)==0);
    assert(visits==2 && !strcmp(storage,"objects"));
    puts("Loose-object scan reports readdir errors: PASS");
    return 0;
}
"""
scan_harness = output / "amiga-loose-scan-harness.c"
scan_executable = output / "amiga-loose-scan-harness"
scan_harness.write_text(scan_prelude + object_source[start:position] + scan_tests)
subprocess.run(
    ["gcc", "-std=c99", "-Wall", "-Wextra", "-Werror",
     str(scan_harness), "-o", str(scan_executable)], check=True
)
subprocess.run([str(scan_executable)], check=True)
