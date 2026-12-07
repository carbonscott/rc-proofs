#!/bin/sh
# How Vim 8.0.0000 and 8.0.1763 were built for this proof: shallow clones of
# github.com/vim/vim at those tags, each built inside bubblewrap with a
# read-only view of the system, no network, and only its own source tree
# writable. lib/libtinfo.so is a symlink to the system's libtinfo.so.6
# (the host has no ncurses development headers installed).
S=/tmp/claude-1000/s/622345803007/scratchpad/vim8
mkdir -p $S/lib && ln -sf /lib/x86_64-linux-gnu/libtinfo.so.6 $S/lib/libtinfo.so
for v in v8.0.0000 v8.0.1763; do
  [ -d $S/$v ] || git clone -q --depth 1 --branch $v https://github.com/vim/vim.git $S/$v
  mkdir -p $S/$v/.tmp
  bwrap --ro-bind / / --dev /dev --proc /proc --bind $S/$v $S/$v --unshare-all --die-with-parent --chdir $S/$v \
    --setenv TMPDIR $S/$v/.tmp --setenv LDFLAGS "-L$S/lib" --setenv CFLAGS "-O2 -fcommon" \
    sh -c './configure --with-features=huge --enable-gui=no --without-x --disable-netbeans --disable-nls --with-tlib=tinfo && make -j2' > $S/$v.build.log 2>&1
  echo "$v: build exit $?"
done
