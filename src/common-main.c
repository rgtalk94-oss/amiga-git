#include "git-compat-util.h"
#include "common-init.h"

#if defined(__AMIGA__)
/* ixemul's crt0 grows the stack to this size; its 16 KiB default overflows. */
int __stack = 1024 * 1024;
#endif

#if defined(__AMIGA__) && defined(AMIGA_VER_NUM) && defined(AMIGA_VER_DATE)
#define AMIGA_VER_STR_(x) #x
#define AMIGA_VER_STR(x) AMIGA_VER_STR_(x)
/* Read by the AmigaDOS Version command. */
__attribute__((used))
static const char amiga_version[] = "$VER: git " AMIGA_VER_STR(AMIGA_VER_NUM)
	" (" AMIGA_VER_STR(AMIGA_VER_DATE) ") " AMIGA_VER_STR(AMIGA_VER_CPU);
#endif

int main(int argc, const char **argv)
{
	int result;

#if defined(__AMIGA__)
	git_amiga_debug("main", "entered");
#endif
	init_git(argv);
#if defined(__AMIGA__)
	git_amiga_debug("main", "init complete");
#endif
	result = cmd_main(argc, argv);

	/* Not exit(3), but a wrapper calling our common_exit() */
	exit(result);
}
