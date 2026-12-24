from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1])
files_source = (root / "src/odb/source-files.c").read_text()
gc_source = (root / "src/builtin/gc.c").read_text()


def extract(source, signature):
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
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define ODB_COUNT_OBJECTS_APPROXIMATE 1
#define DIV_ROUND_UP(n,d) (((n)+(d)-1)/(d))
#define ODB_OPTIMIZE_INCREMENTAL 0
#define ODB_OPTIMIZE_GEOMETRIC 1
#define EXISTING_PACKS_INIT {0}
#define STRING_LIST_INIT_DUP {0}
#define _(s) (s)
#define BUG(...) abort()
struct repository { int unused; };
struct object_database { struct repository *repo; };
struct odb_source { struct object_database *odb; };
struct loose { struct odb_source base; };
struct dirs { struct loose *loose; };
struct odb_source_files { struct dirs *dirs; };
struct odb_optimize_options { int strategy; };
struct pack_geometry { int split_factor, split; };
struct pack_objects_args { int local; };
struct existing_packs { struct repository *repo; };
struct string_list { int unused; };
static int count_error, count_calls, pack_count, split, config_auto=6700;
static unsigned long count_value;
static struct odb_source_files fake_files;
static struct odb_source_files *odb_source_files_downcast(struct odb_source *source)
{ (void)source; return &fake_files; }
static int odb_source_count_objects(struct odb_source *source,int flags,unsigned long *out)
{ (void)source; (void)flags; ++count_calls; *out=count_value; return count_error; }
static int too_many_packs(struct odb_source_files *files,int limit)
{ (void)files; (void)limit; return pack_count; }
static int repo_config_get_int(struct repository *repo,const char *name,int *out)
{
    (void)repo;
    if (!strcmp(name,"gc.auto") || !strcmp(name,"maintenance.geometric-repack.auto"))
        *out=config_auto;
    return 0;
}
static void existing_packs_collect(struct existing_packs *p,struct string_list *s)
{ (void)p; (void)s; }
static void pack_geometry_init(struct pack_geometry *g,struct existing_packs *p,
    struct pack_objects_args *args)
{ (void)p; (void)args; g->split=split; }
static void pack_geometry_split(struct pack_geometry *g) { (void)g; }
static void existing_packs_release(struct existing_packs *p) { (void)p; }
static void pack_geometry_release(struct pack_geometry *g) { (void)g; }
"""

tests = r"""
int main(void)
{
    struct repository repo={0};
    struct object_database db={&repo};
    struct odb_source source={&db};
    struct loose loose={{&db}};
    struct dirs dirs={&loose};
    struct odb_optimize_options opts={ODB_OPTIMIZE_INCREMENTAL};
    fake_files.dirs=&dirs;
    count_error=-1;
    assert(odb_source_files_optimize_required(&source,&opts)==-1);
    opts.strategy=ODB_OPTIMIZE_GEOMETRIC;
    assert(odb_source_files_optimize_required(&source,&opts)==-1);
    count_error=0; count_value=0;
    assert(odb_source_files_optimize_required(&source,&opts)==0);
    count_value=7000;
    assert(odb_source_files_optimize_required(&source,&opts)==1);
    count_error=-1; count_calls=0; split=1;
    assert(odb_source_files_optimize_required(&source,&opts)==1 && count_calls==0);
    opts.strategy=ODB_OPTIMIZE_INCREMENTAL; split=0; pack_count=1;
    assert(odb_source_files_optimize_required(&source,&opts)==1 && count_calls==0);
    pack_count=0; config_auto=0;
    assert(odb_source_files_optimize_required(&source,&opts)==0 && count_calls==0);
    puts("Maintenance thresholds: PASS (error, below, above, disabled, short-circuit)");
    return 0;
}
"""

harness = output / "amiga-maintenance-errors-harness.c"
executable = output / "amiga-maintenance-errors-harness"
harness.write_text(
    prelude
    + extract(files_source, "static int too_many_loose_objects(")
    + extract(files_source, "int odb_source_files_optimize_required(")
    + tests
)
subprocess.run(
    ["gcc", "-std=c99", "-Wall", "-Wextra", "-Werror",
     str(harness), "-o", str(executable)], check=True
)
subprocess.run([str(executable)], check=True)

task_prelude = r"""
#include <assert.h>
#include <stdio.h>
#define _(s) (s)
struct repository { int unused; };
struct gc_config { int unused; };
struct maintenance_run_opts { int auto_flag; };
typedef int (*maintenance_task_fn)(struct maintenance_run_opts *,struct gc_config *);
struct maintenance_task {
    const char *name;
    maintenance_task_fn foreground, background;
    int (*auto_condition)(struct gc_config *);
};
enum task_phase { TASK_PHASE_FOREGROUND, TASK_PHASE_BACKGROUND };
enum auto_gc_hook_result { AUTO_GC_HOOK_UNDECIDED, AUTO_GC_HOOK_RUN, AUTO_GC_HOOK_SKIP };
static int condition_result, calls, hooks, errors;
static int condition(struct gc_config *cfg) { (void)cfg; return condition_result; }
static int run_task(struct maintenance_run_opts *opts,struct gc_config *cfg)
{ (void)opts; (void)cfg; ++calls; return 0; }
static int run_hooks(struct repository *repo,const char *name)
{ (void)repo; (void)name; ++hooks; return 0; }
static int error(const char *fmt,const char *name)
{ (void)fmt; (void)name; ++errors; return -1; }
static void trace2_region_enter(const char *region,const char *name,struct repository *repo)
{ (void)region; (void)name; (void)repo; }
static void trace2_region_leave(const char *region,const char *name,struct repository *repo)
{ (void)region; (void)name; (void)repo; }
"""

task_tests = r"""
int main(void)
{
    struct maintenance_task task={"gc",run_task,run_task,condition};
    struct repository repo={0};
    struct maintenance_run_opts opts={1};
    struct gc_config cfg={0};
    enum auto_gc_hook_result hook=AUTO_GC_HOOK_UNDECIDED;
    condition_result=-1;
    assert(maybe_run_task(&task,&repo,&opts,&cfg,TASK_PHASE_FOREGROUND,&hook)<0);
    assert(errors==1 && hooks==0 && calls==0 && hook==AUTO_GC_HOOK_UNDECIDED);
    condition_result=0;
    assert(maybe_run_task(&task,&repo,&opts,&cfg,TASK_PHASE_FOREGROUND,&hook)==0);
    assert(hooks==0 && calls==0);
    condition_result=1;
    assert(maybe_run_task(&task,&repo,&opts,&cfg,TASK_PHASE_FOREGROUND,&hook)==0);
    assert(hooks==1 && calls==1 && hook==AUTO_GC_HOOK_RUN);
    puts("Maintenance task: PASS (error stops hooks and task; false; true)");
    return 0;
}
"""

task_harness = output / "amiga-maintenance-task-harness.c"
task_executable = output / "amiga-maintenance-task-harness"
task_harness.write_text(
    task_prelude + extract(gc_source, "static int maybe_run_task(") + task_tests
)
subprocess.run(
    ["gcc", "-std=c99", "-Wall", "-Wextra", "-Werror",
     str(task_harness), "-o", str(task_executable)], check=True
)
subprocess.run([str(task_executable)], check=True)
