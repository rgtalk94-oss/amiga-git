#define __USE_NEW_TIMEVAL__
#define _SYS_MBUF_H_
#define SYS_MBUF_H
#define NET_ROUTE_H

#include <sys/param.h>
#include <errno.h>
#include <libraries/bsdsocket.h>
#define LIBRARIES_BSDSOCKET_H
#include <proto/exec.h>
#include <proto/bsdsocket.h>
#include <bsdsocket/socketbasetags.h>

extern struct Library *SocketBase;

int git_amiga_open_socketbase(void)
{
	SocketBase = OpenLibrary("bsdsocket.library", 3);
	if (!SocketBase)
		return -1;

	if (SocketBaseTags(
		SBTM_SETVAL(SBTC_BREAKMASK), 0,
		SBTM_SETVAL(SBTC_ERRNOLONGPTR), (ULONG)&errno,
		TAG_END)) {
		CloseLibrary(SocketBase);
		SocketBase = NULL;
		return -1;
	}

	return 0;
}

void git_amiga_close_socketbase(void)
{
	if (SocketBase) {
		CloseLibrary(SocketBase);
		SocketBase = NULL;
	}
}