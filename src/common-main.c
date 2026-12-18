#include "git-compat-util.h"
#include "common-init.h"

#if defined(__AMIGA__)
/*
 * ixemul's crt0 switches every Git process to a stack of this size; its
 * 16 KiB default overflows.  The deepest use measured on AmigaOS was 72 KiB
 * (clone, with a 64 KiB packet buffer on the stack), so 256 KiB leaves room
 * while saving 768 KiB per process compared to 1 MiB.
 */
int __stack = 256 * 1024;
#endif

#if defined(__AMIGA__) && defined(AMIGA_GIT_VERSION) && defined(AMIGA_VER_DATE)
#define AMIGA_VER_STR_(x) #x
#define AMIGA_VER_STR(x) AMIGA_VER_STR_(x)
/* Read by the AmigaDOS Version command: port version first, then upstream. */
__attribute__((used))
static const char amiga_version[] = "$VER: Amiga-Git "
	AMIGA_VER_STR(AMIGA_GIT_VERSION) " (" AMIGA_VER_STR(AMIGA_VER_DATE)
	") Git " AMIGA_VER_STR(AMIGA_GIT_UPSTREAM) " "
	AMIGA_VER_STR(AMIGA_VER_CPU);
#endif

int main(int argc, const char **argv)
{
	int result;

	init_git(argv);
	result = cmd_main(argc, argv);

	/* Not exit(3), but a wrapper calling our common_exit() */
	exit(result);
}
