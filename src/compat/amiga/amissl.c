#include "git-compat-util.h"

#include <exec/libraries.h>
#include <utility/tagitem.h>
#include <proto/exec.h>
#include <libraries/amisslmaster.h>
#include <proto/amisslmaster.h>
#include <amissl/tags.h>

extern struct Library *SocketBase;
extern struct Library *AmiSSLBase;
extern struct Library *AmiSSLExtBase;
extern struct Library *AmiSSLMasterBase;

int git_amiga_open_socketbase(void);
void git_amiga_close_socketbase(void);

static void close_amissl(void)
{
	if (AmiSSLBase) {
		CloseAmiSSL();
		AmiSSLBase = NULL;
		AmiSSLExtBase = NULL;
	}
	if (AmiSSLMasterBase) {
		CloseLibrary(AmiSSLMasterBase);
		AmiSSLMasterBase = NULL;
	}
	git_amiga_close_socketbase();
}

void git_amiga_init_amissl(void)
{
	static int initialized;

	if (initialized)
		return;

	if (git_amiga_open_socketbase())
		die("unable to open or configure bsdsocket.library");

	AmiSSLMasterBase = OpenLibrary("amisslmaster.library",
				       AMISSLMASTER_MIN_VERSION);
	if (!AmiSSLMasterBase) {
		git_amiga_close_socketbase();
		die("unable to open amisslmaster.library");
	}

	if (OpenAmiSSLTags(AMISSL_CURRENT_VERSION,
		AmiSSL_UsesOpenSSLStructs, TRUE,
		AmiSSL_GetAmiSSLBase, (ULONG)&AmiSSLBase,
		AmiSSL_GetAmiSSLExtBase, (ULONG)&AmiSSLExtBase,
		AmiSSL_SocketBase, (ULONG)SocketBase,
		AmiSSL_ErrNoPtr, (ULONG)&errno,
		TAG_END)) {
		CloseLibrary(AmiSSLMasterBase);
		AmiSSLMasterBase = NULL;
		git_amiga_close_socketbase();
		die("unable to initialize AmiSSL");
	}

	atexit(close_amissl);
	initialized = 1;
}