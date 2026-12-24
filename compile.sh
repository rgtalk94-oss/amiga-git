#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SDK_IMAGE=${GIT_AMIGA_SDK_IMAGE:-amiga-git-sdk:gcc16.2}
CPU=${GIT_AMIGA_CPU:-68060}
JOBS=${GIT_AMIGA_JOBS:-2}
STACK_USAGE=${GIT_AMIGA_STACK_USAGE:-0}

case "$#" in
	0) ;;
	1)
		case "$1" in
			--help|-h)
				printf '%s\n' \
					'Usage: ./compile.sh' \
					'Build Git for AmigaOS 3 with GCC 16.2, ixemul and AmiSSL HTTPS.' \
					'Environment: GIT_AMIGA_SDK_IMAGE, GIT_AMIGA_CPU (68020 or 68060),' \
					'             GIT_AMIGA_JOBS, GIT_AMIGA_DATE (dd.mm.yyyy, default today),' \
					'             GIT_AMIGA_STACK_USAGE (0 or 1; emit GCC .su files)'
				exit 0
				;;
			*) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
		esac
		;;
	*) printf '%s\n' 'This script accepts no positional arguments; use --help.' >&2; exit 2 ;;
esac

case "$CPU" in
	68020) CPU_FLAGS='-mcpu=68020 -mtune=68020-60' ;;
	68060) CPU_FLAGS='-mcpu=68060 -mtune=68060' ;;
	*) printf 'Unsupported CPU: %s (choose 68020 or 68060).\n' "$CPU" >&2; exit 2 ;;
esac

case "$STACK_USAGE" in
	0) STACK_FLAGS= ;;
	1) STACK_FLAGS=-fstack-usage ;;
	*) printf 'Invalid GIT_AMIGA_STACK_USAGE: %s (choose 0 or 1).\n' "$STACK_USAGE" >&2; exit 2 ;;
esac

case "$JOBS" in
	''|*[!0-9]*) printf 'Invalid job count: %s\n' "$JOBS" >&2; exit 2 ;;
esac
if [ "$JOBS" -lt 1 ]; then
	printf '%s\n' 'GIT_AMIGA_JOBS must be greater than zero.' >&2
	exit 2
fi

AMIGA_GIT_VERSION=$(tr -d '\r' < "$SCRIPT_DIR/AMIGA-VERSION" 2>/dev/null |
	sed -n '1{/^[0-9][0-9]*\.[0-9][0-9]*$/p;}' || true)
if [ -z "$AMIGA_GIT_VERSION" ]; then
	printf '%s\n' 'AMIGA-VERSION must contain the Amiga-Git version as <major>.<minor>.' >&2
	exit 1
fi
GIT_UPSTREAM_VERSION=$(sed -n 's/^DEF_VER=v\([0-9][0-9A-Za-z.-]*\)$/\1/p' \
	"$SCRIPT_DIR/src/GIT-VERSION-GEN")
if [ -z "$GIT_UPSTREAM_VERSION" ]; then
	printf '%s\n' 'Cannot read the Git version from src/GIT-VERSION-GEN.' >&2
	exit 1
fi
AMIGA_DATE=${GIT_AMIGA_DATE:-$(date +%d.%m.%Y)}
case "$AMIGA_DATE" in
	[0-3][0-9].[01][0-9].[0-9][0-9][0-9][0-9]) ;;
	*) printf 'Invalid GIT_AMIGA_DATE: %s (expected dd.mm.yyyy)\n' "$AMIGA_DATE" >&2; exit 2 ;;
esac
VERSION_FLAGS="-DAMIGA_GIT_VERSION=$AMIGA_GIT_VERSION -DAMIGA_GIT_UPSTREAM=$GIT_UPSTREAM_VERSION -DAMIGA_VER_DATE=$AMIGA_DATE -DAMIGA_VER_CPU=$CPU"

if ! command -v docker >/dev/null 2>&1; then
	printf '%s\n' 'docker is required to cross-compile Git for AmigaOS 3.' >&2
	exit 1
fi
if ! docker image inspect "$SDK_IMAGE" >/dev/null 2>&1; then
	printf 'Building the AmigaOS SDK image %s from sdk/Dockerfile...\n' "$SDK_IMAGE"
	docker build -t "$SDK_IMAGE" "$SCRIPT_DIR/sdk"
fi

COMPILER_VERSION=$(docker run --rm --entrypoint m68k-amigaos-gcc \
	"$SDK_IMAGE" --version 2>&1 || true)
case "$COMPILER_VERSION" in
	*16.2*) ;;
	*)
		printf '%s\n' 'The selected SDK image does not provide GCC 16.2.' >&2
		printf '%s\n' "$COMPILER_VERSION" >&2
		exit 1
		;;
esac

# Build libcurl against AmiSSL's OpenSSL-compatible stubs. The SDK's native
# Amiga headers need the POSIX time types included before AmiSSL headers.
docker run --rm --user "$(id -u):$(id -g)" \
	-e GIT_AMIGA_CPU="$CPU" -e GIT_AMIGA_CPU_FLAGS="$CPU_FLAGS" \
	-e GIT_AMIGA_JOBS="$JOBS" -e GIT_AMIGA_VERSION_FLAGS="$VERSION_FLAGS" \
	-e GIT_AMIGA_STACK_FLAGS="$STACK_FLAGS" \
	-v "$SCRIPT_DIR:/project" -w /project/src --entrypoint sh "$SDK_IMAGE" -ec '
SDK=/opt/m68k-amigaos/m68k-amigaos
CURL_VERSION=8.12.1
CURL_SHA256=7b40ea64947e0b440716a4d7f0b7aa56230a5341c8377d7b609649d4aea8dbcf
CURL_SOURCE_DIR="/tmp/curl-$CURL_VERSION"
OPENSSL_PREFIX=/tmp/amissl-openssl

mkdir -p "$OPENSSL_PREFIX/lib"
ln -s "$SDK/include" "$OPENSSL_PREFIX/include"
ln -s "$SDK/lib/libamisslstubs.a" "$OPENSSL_PREFIX/lib/libssl.a"
ln -s "$SDK/lib/libamisslstubs.a" "$OPENSSL_PREFIX/lib/libcrypto.a"

curl -fsSLo "/tmp/curl-$CURL_VERSION.tar.gz" \
	"https://curl.se/download/curl-$CURL_VERSION.tar.gz"
printf "%s  %s\n" "$CURL_SHA256" "/tmp/curl-$CURL_VERSION.tar.gz" | sha256sum -c -
tar -xzf "/tmp/curl-$CURL_VERSION.tar.gz" -C /tmp

cd "$CURL_SOURCE_DIR"
CC=m68k-amigaos-gcc AR=m68k-amigaos-ar RANLIB=m68k-amigaos-ranlib \
curl_cv_in_addr_t_equiv="unsigned long" \
CFLAGS="-std=gnu17 -Os -fgnu89-inline $GIT_AMIGA_CPU_FLAGS -mcrt=ixemul" \
CPPFLAGS="-DUSE_AMISSL -D__USE_NEW_TIMEVAL__ -Dsocklen_t=int -include sys/time.h -I$SDK/ndk-include -I$SDK/include" \
LDFLAGS="-mcrt=ixemul -L$OPENSSL_PREFIX/lib -Wl,--allow-multiple-definition -Wl,--defsym,_AmiSSLBase=0 -Wl,--defsym,_AmiSSLExtBase=0" \
./configure --host=m68k-amigaos --prefix=/tmp/curl-amiga \
	--disable-shared --enable-static \
	--disable-ftp --disable-file --disable-ldap --disable-ldaps \
	--disable-rtsp --disable-dict --disable-telnet --disable-tftp \
	--disable-pop3 --disable-imap --disable-smb --disable-smtp \
	--disable-gopher --disable-mqtt --disable-manual \
	--without-zstd --without-brotli --without-libpsl --without-libssh2 \
	--without-ca-bundle --without-ca-path --with-ca-fallback \
	--with-openssl="$OPENSSL_PREFIX" >/tmp/curl-config.log 2>&1
grep -q "^#define CURL_CA_FALLBACK 1" lib/curl_config.h
make -C lib -j"$GIT_AMIGA_JOBS" \
	CPPFLAGS="-DUSE_AMISSL -D__USE_NEW_TIMEVAL__ -include sys/time.h -include netdb.h -I$SDK/ndk-include -I$SDK/include" \
	libcurl.la >/tmp/curl-make.log 2>&1

cd /project/src
# ixemul uses K&R signal prototypes (C23 breaks them) and its libc defines
# localtime_r and gmtime_r twice.
make -B -j"$GIT_AMIGA_JOBS" git git-remote-http \
	uname_S=AmigaOS uname_M=m68k HOST_CPU=m68k \
	OBJECT_CREATION_USES_RENAMES=YesPlease \
	CC=m68k-amigaos-gcc AR=m68k-amigaos-gcc-ar \
	CFLAGS="-std=gnu17 -Oz -flto=$GIT_AMIGA_JOBS -fomit-frame-pointer -fgnu89-inline -DGIT_AMIGA_SMALL_MEMORY $GIT_AMIGA_CPU_FLAGS -mcrt=ixemul $GIT_AMIGA_VERSION_FLAGS $GIT_AMIGA_STACK_FLAGS" \
	LDFLAGS="-mcrt=ixemul -Wl,--allow-multiple-definition" \
	NO_OPENSSL=YesPlease NO_EXPAT=YesPlease \
	NO_GETTEXT=YesPlease NO_ICONV=YesPlease \
	NO_PERL=YesPlease NO_PYTHON=YesPlease NO_TCLTK=YesPlease \
	NO_PTHREADS=YesPlease NO_UNIX_SOCKETS=YesPlease NO_IPV6=YesPlease \
	NO_STRLCPY=YesPlease NO_NSEC=YesPlease NO_PREAD=YesPlease \
	NO_STRTOUMAX=YesPlease \
	NO_TRUSTABLE_FILEMODE=YesPlease \
	NO_RUST=YesPlease \
	prefix=/usr/local gitexecdir=bin \
	RUNTIME_PREFIX=YesPlease HAVE_AMIGA_PROGRAM_DIR=YesPlease \
	CURL_CONFIG=/bin/false \
	CURL_CFLAGS="-I$CURL_SOURCE_DIR/include -include netdb.h" \
	CURL_LDFLAGS="-L$CURL_SOURCE_DIR/lib/.libs -lcurl -latomic -L$SDK/lib -lamisslstubs -lamisslauto -lz"
test -x ./git && test -x ./git-remote-http
mkdir -p /project/bin
# One curl helper serves http, https, ftp and ftps; see transport-helper.c.
rm -f /project/bin/git-remote-http
mv git /project/bin/
mv git-remote-http /project/bin/git-remote-https
test -x /project/bin/git && test -x /project/bin/git-remote-https
'
printf 'Built Amiga-Git %s (Git %s) for AmigaOS 3 (%s) with GCC 16.2 and AmiSSL HTTPS: %s/bin/git\n' \
	"$AMIGA_GIT_VERSION" "$GIT_UPSTREAM_VERSION" "$CPU" "$SCRIPT_DIR"