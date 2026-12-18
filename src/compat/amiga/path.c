/* Kept apart from git-compat-util.h: NDK and ixemul headers conflict. */
#include <dos/dosextens.h>
#include <proto/exec.h>
#include <proto/dos.h>
#include <string.h>

int amiga_is_volume_path(const char *path);
int amiga_volume_path_to_posix(const char *path, char *buf, unsigned long len);

/* Length of the "NAME" in "NAME:rest", or 0 if path has no DOS prefix. */
static unsigned long dos_prefix_len(const char *path)
{
	unsigned long i;

	for (i = 0; path[i]; i++) {
		if (path[i] == ':')
			return i;
		if (path[i] == '/' || path[i] == '@' || path[i] == '[')
			return 0;
	}
	return 0;
}

/*
 * True if path starts with an existing device, volume or assign name, such
 * as "RAM:x" or "Work:git". Looking up the DOS list never opens a requester,
 * so SSH targets such as "host:repo.git" stay remote unless an assign shares
 * the host name.
 */
int amiga_is_volume_path(const char *path)
{
	struct ExecBase *SysBase = *(struct ExecBase **)4;
	struct DosLibrary *DOSBase;
	struct DosList *dl;
	unsigned long len = dos_prefix_len(path);
	char name[108];
	int found;

	if (!len || len >= sizeof(name))
		return 0;
	memcpy(name, path, len);
	name[len] = '\0';

	DOSBase = (struct DosLibrary *)OpenLibrary((CONST_STRPTR)"dos.library", 36);
	if (!DOSBase)
		return 0;
	dl = LockDosList(LDF_DEVICES | LDF_VOLUMES | LDF_ASSIGNS | LDF_READ);
	found = FindDosEntry(dl, (STRPTR)name,
			     LDF_DEVICES | LDF_VOLUMES | LDF_ASSIGNS) != NULL;
	UnLockDosList(LDF_DEVICES | LDF_VOLUMES | LDF_ASSIGNS | LDF_READ);
	CloseLibrary((struct Library *)DOSBase);
	return found;
}

/*
 * Converts "NAME:rest" to the ixemul form "/Volume/dir/rest". Only the
 * NAME: part must exist, so new clone destinations can be converted.
 * Returns 0 on success, -1 if path is not a convertible volume path.
 */
int amiga_volume_path_to_posix(const char *path, char *buf, unsigned long len)
{
	struct ExecBase *SysBase = *(struct ExecBase **)4;
	struct DosLibrary *DOSBase;
	struct Process *me;
	APTR old_window;
	unsigned long prefix = dos_prefix_len(path);
	unsigned long vol_len, dir_len, rest_len;
	const char *rest = path + prefix + 1;
	char root[112], name[1024];
	char *colon;
	BPTR lock;
	int ok = 0;

	if (!prefix || prefix + 2 > sizeof(root) || *rest == '/' ||
	    !amiga_is_volume_path(path))
		return -1;
	memcpy(root, path, prefix + 1);
	root[prefix + 1] = '\0';

	DOSBase = (struct DosLibrary *)OpenLibrary((CONST_STRPTR)"dos.library", 36);
	if (!DOSBase)
		return -1;
	/* An empty drive must fail instead of asking for a disk. */
	me = (struct Process *)FindTask(NULL);
	old_window = me->pr_WindowPtr;
	me->pr_WindowPtr = (APTR)-1;
	lock = Lock((STRPTR)root, SHARED_LOCK);
	if (lock) {
		ok = NameFromLock(lock, (STRPTR)name, sizeof(name));
		UnLock(lock);
	}
	me->pr_WindowPtr = old_window;
	CloseLibrary((struct Library *)DOSBase);
	if (!ok)
		return -1;

	colon = strchr(name, ':');
	if (!colon || colon == name)
		return -1;
	vol_len = colon - name;
	dir_len = strlen(colon + 1);
	while (dir_len && colon[dir_len] == '/')
		dir_len--;
	rest_len = strlen(rest);
	if (1 + vol_len + (dir_len ? 1 + dir_len : 0) +
	    (rest_len ? 1 + rest_len : 0) + 1 > len)
		return -1;

	*buf++ = '/';
	memcpy(buf, name, vol_len);
	buf += vol_len;
	if (dir_len) {
		*buf++ = '/';
		memcpy(buf, colon + 1, dir_len);
		buf += dir_len;
	}
	if (rest_len) {
		*buf++ = '/';
		memcpy(buf, rest, rest_len);
		buf += rest_len;
	}
	*buf = '\0';
	return 0;
}

/*
 * Some Amiga DOS handlers make ixemul opendir() fail without setting errno
 * when an object-directory fanout is absent.  Confirm absence with dos.library
 * so callers can distinguish the normal missing-directory case from I/O errors.
 */
int amiga_path_is_missing(const char *path)
{
	struct ExecBase *SysBase = *(struct ExecBase **)4;
	struct DosLibrary *DOSBase;
	struct Process *me;
	APTR old_window;
	BPTR lock;
	LONG dos_error = 0;
	int missing;

	DOSBase = (struct DosLibrary *)OpenLibrary((CONST_STRPTR)"dos.library", 36);
	if (!DOSBase)
		return 0;
	me = (struct Process *)FindTask(NULL);
	old_window = me->pr_WindowPtr;
	me->pr_WindowPtr = (APTR)-1;
	lock = Lock((STRPTR)path, SHARED_LOCK);
	if (lock)
		UnLock(lock);
	else
		dos_error = IoErr();
	me->pr_WindowPtr = old_window;
	CloseLibrary((struct Library *)DOSBase);
	missing = dos_error == ERROR_OBJECT_NOT_FOUND ||
		dos_error == ERROR_DIR_NOT_FOUND;
	return missing;
}
