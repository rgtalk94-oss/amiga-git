# AmigaOS 3 cross SDK for Amiga-Git: GCC 16.2, ixemul, AmiSSL and z.library.
FROM docker.io/amigadev/crosstools:m68k-amigaos-gcc10

USER 0:0

RUN set -eu; \
    mkdir -p /tmp/amiga-git-zlib-sdk \
        /opt/m68k-amigaos/m68k-amigaos/include \
        /opt/m68k-amigaos/m68k-amigaos/runtime/Libs; \
    curl -fsSL https://github.com/salass00/z_lib/releases/download/V2.1/z_lib.m68k-amigaos.lha \
        -o /tmp/z_lib.m68k-amigaos.lha; \
    printf '%s  %s\n' \
        3a2c42113f413b6dc10291c5e49577c267762e9f17239fc40e0ae7131a2f790a \
        /tmp/z_lib.m68k-amigaos.lha | sha256sum -c -; \
    cd /tmp/amiga-git-zlib-sdk; \
    lha x /tmp/z_lib.m68k-amigaos.lha; \
    cp -a z_lib/Developer/include/include_h/. \
        /opt/m68k-amigaos/m68k-amigaos/include/; \
    cp z_lib/Libs/z.library.020 \
        /opt/m68k-amigaos/m68k-amigaos/runtime/Libs/; \
    test -f /opt/m68k-amigaos/m68k-amigaos/include/proto/z.h; \
    test -f /opt/m68k-amigaos/m68k-amigaos/runtime/Libs/z.library.020; \
    chmod -R a+rX /opt/m68k-amigaos/m68k-amigaos/include \
        /opt/m68k-amigaos/m68k-amigaos/runtime/Libs; \
    rm -rf /tmp/amiga-git-zlib-sdk /tmp/z_lib.m68k-amigaos.lha