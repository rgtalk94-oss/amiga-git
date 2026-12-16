#define USE_THE_REPOSITORY_VARIABLE

#include "git-compat-util.h"
#include "common-init.h"
#include "exec-cmd.h"
#include "gettext.h"
#include "attr.h"
#include "odb.h"
#include "parse.h"
#include "repository.h"
#include "replace-object.h"
#include "setup.h"
#include "strbuf.h"
#include "trace2.h"

#ifdef __AMIGA__
void git_amiga_debug(const char *component, const char *event)
{
	const char *path;
	int fd = 2;
	int close_fd = 0;

	if (!getenv("GIT_AMIGA_DEBUG"))
		return;
	path = getenv("GIT_AMIGA_DEBUG_FILE");
	if (path && *path) {
		fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0666);
		if (fd >= 0)
			close_fd = 1;
		else
			fd = 2;
	}
	write(fd, "amiga-", sizeof("amiga-") - 1);
	write(fd, component, strlen(component));
	write(fd, ": ", 2);
	write(fd, event, strlen(event));
	write(fd, "\n", 1);
	if (close_fd)
		close(fd);
}

static void amiga_init_log(const char *step)
{
	git_amiga_debug("init", step);
}
#endif

/*
 * Many parts of Git have subprograms communicate via pipe, expect the
 * upstream of a pipe to die with SIGPIPE when the downstream of a
 * pipe does not need to read all that is written.  Some third-party
 * programs that ignore or block SIGPIPE for their own reason forget
 * to restore SIGPIPE handling to the default before spawning Git and
 * break this carefully orchestrated machinery.
 *
 * Restore the way SIGPIPE is handled to default, which is what we
 * expect.
 */
static void restore_sigpipe_to_default(void)
{
	sigset_t unblock;

	sigemptyset(&unblock);
	sigaddset(&unblock, SIGPIPE);
	sigprocmask(SIG_UNBLOCK, &unblock, NULL);
	signal(SIGPIPE, SIG_DFL);
}

static void setup_environment(void)
{
	char *git_replace_ref_base;
	const char *replace_ref_base;

	if (getenv(NO_REPLACE_OBJECTS_ENVIRONMENT))
		disable_replace_refs();
	replace_ref_base = getenv(GIT_REPLACE_REF_BASE_ENVIRONMENT);
	git_replace_ref_base = xstrdup(replace_ref_base ? replace_ref_base
							  : "refs/replace/");
	update_ref_namespace(NAMESPACE_REPLACE, git_replace_ref_base);

	if (git_env_bool(NO_LAZY_FETCH_ENVIRONMENT, 0))
		the_repository->fetch_if_missing = 0;
}

void init_git(const char **argv)
{
	struct strbuf tmp = STRBUF_INIT;

	#ifdef __AMIGA__
	amiga_init_log("before trace2_initialize_clock");
	#endif
	trace2_initialize_clock();
	#ifdef __AMIGA__
	amiga_init_log("after trace2_initialize_clock");
	amiga_init_log("before sanitize_stdfds");
	#endif

	/*
	 * Always open file descriptors 0/1/2 to avoid clobbering files
	 * in die().  It also avoids messing up when the pipes are dup'ed
	 * onto stdin/stdout/stderr in the child processes we spawn.
	 */
	sanitize_stdfds();
	#ifdef __AMIGA__
	amiga_init_log("after sanitize_stdfds");
	amiga_init_log("before restore_sigpipe_to_default");
	#endif
	restore_sigpipe_to_default();
	#ifdef __AMIGA__
	amiga_init_log("after restore_sigpipe_to_default");
	amiga_init_log("before git_resolve_executable_dir");
	#endif

	git_resolve_executable_dir(argv[0]);
	#ifdef __AMIGA__
	amiga_init_log("after git_resolve_executable_dir");
	amiga_init_log("before setlocale");
	#endif

	setlocale(LC_CTYPE, "");
	#ifdef __AMIGA__
	amiga_init_log("after setlocale");
	amiga_init_log("before git_setup_gettext");
	#endif
	git_setup_gettext();
	#ifdef __AMIGA__
	amiga_init_log("after git_setup_gettext");
	amiga_init_log("before initialize_repository");
	#endif

	initialize_repository(the_repository);
	#ifdef __AMIGA__
	amiga_init_log("after initialize_repository");
	amiga_init_log("before setup_environment");
	#endif
	setup_environment();
	#ifdef __AMIGA__
	amiga_init_log("after setup_environment");
	amiga_init_log("before attr_start");
	#endif

	attr_start();
	#ifdef __AMIGA__
	amiga_init_log("after attr_start");
	amiga_init_log("before trace2_initialize");
	#endif

	trace2_initialize();
	#ifdef __AMIGA__
	amiga_init_log("after trace2_initialize");
	amiga_init_log("before trace2_cmd_start");
	#endif
	trace2_cmd_start(argv);
	#ifdef __AMIGA__
	amiga_init_log("after trace2_cmd_start");
	amiga_init_log("before trace2_collect_process_info");
	#endif
	trace2_collect_process_info(TRACE2_PROCESS_INFO_STARTUP);
	#ifdef __AMIGA__
	amiga_init_log("after trace2_collect_process_info");
	amiga_init_log("before strbuf_getcwd");
	#endif

	if (!strbuf_getcwd(&tmp))
		tmp_original_cwd = strbuf_detach(&tmp, NULL);
	#ifdef __AMIGA__
	amiga_init_log("after strbuf_getcwd");
	#endif
}
