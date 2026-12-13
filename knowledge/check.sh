#!/bin/sh
set -eu
[ "$(uname -s)" = Linux ]
testdir=$(mktemp -d)
trap 'rm -f "$testdir/probe" && rmdir "$testdir"' EXIT
printf '#!/bin/sh\r\necho ok\r\n' > "$testdir/probe"
chmod u+x "$testdir/probe"
if "$testdir/probe" 2>/dev/null; then exit 1; fi
sed -i 's/\r$//' "$testdir/probe"
test "$("$testdir/probe")" = ok
echo "linux-crlf PASS $(uname -sr)"
