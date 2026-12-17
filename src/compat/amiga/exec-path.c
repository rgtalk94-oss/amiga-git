/* Kept apart from git-compat-util.h: NDK and ixemul headers conflict. */
#include <proto/exec.h>
#include <proto/dos.h>
#include <string.h>

int amiga_get_program_dir(char *buf, unsigned long len);

/* Stores PROGDIR: as an ixemul path ("Work:git/bin" -> "/Work/git/bin"). */
int amiga_get_program_dir(char *buf, unsigned long len)
{
	struct ExecBase *SysBase = *(struct ExecBase **)4;
	struct DosLibrary *DOSBase;
	char name[1024];
	const char *rest;
	char *colon;
	unsigned long vol_len, rest_len;
	BPTR dir;
	int ok = 0;

	DOSBase = (struct DosLibrary *)OpenLibrary((CONST_STRPTR)"dos.library", 36);
	if (!DOSBase)
		return -1;
	dir = GetProgramDir();
	if (dir)
		ok = NameFromLock(dir, (STRPTR)name, sizeof(name));
	CloseLibrary((struct Library *)DOSBase);
	if (!ok)
		return -1;

	colon = strchr(name, ':');
	if (!colon || colon == name)
		return -1;
	vol_len = colon - name;
	rest = colon + 1;
	rest_len = strlen(rest);
	while (rest_len && rest[rest_len - 1] == '/')
		rest_len--;
	if (1 + vol_len + (rest_len ? 1 + rest_len : 0) + 1 > len)
		return -1;

	buf[0] = '/';
	memcpy(buf + 1, name, vol_len);
	buf += 1 + vol_len;
	if (rest_len) {
		*buf++ = '/';
		memcpy(buf, rest, rest_len);
		buf += rest_len;
	}
	*buf = '\0';
	return 0;
}
