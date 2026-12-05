#!/bin/bash
# Reproduces, on a real g.parser, each finding the Lean model proves.
# Usage: BUILD=/path/to/cmake/build ./repro.sh   (build with: ninja g.parser lock)
B=${BUILD:-/tmp/gbuild}/output/lib/grass86
D=$(mktemp -d); mkdir -p $D/db/XY/PERMANENT
printf 'proj: 0\nzone: 0\nnorth: 10\nsouth: 0\neast: 10\nwest: 0\ncols: 10\nrows: 10\ne-w resol: 1\nn-s resol: 1\ntop: 1\nbottom: 0\ncols3: 10\nrows3: 10\ndepths: 1\ne-w resol3: 1\nn-s resol3: 1\ntb resol: 1\n' > $D/db/XY/PERMANENT/WIND
printf "GISDBASE: $D/db\nLOCATION_NAME: XY\nMAPSET: PERMANENT\n" > $D/gisrc
export GISBASE=$B GISRC=$D/gisrc GRASS_ETCDIR=$B/etc LD_LIBRARY_PATH=$B/lib
hdr(){ printf '#!/usr/bin/env python3\n# %%module\n# %% description: t\n# %%end\n'; }
opt(){ printf '# %%option\n# %% key: %s\n# %% description: d\n' "$1"; shift; for l in "$@"; do printf '# %% %s\n' "$l"; done; printf '# %%end\n'; }
flg(){ printf '# %%flag\n# %% key: %s\n# %% description: d\n' "$1"; shift; for l in "$@"; do printf '# %% %s\n' "$l"; done; printf '# %%end\n'; }
t(){ # t "label" script args...  (expectation is in the label)
  local label=$1 s=$D/$2; shift 2
  out=$($B/bin/g.parser -s $s "$@" 2>&1); rc=$?
  printf '%-58s rc=%d  %s\n' "$label" $rc "$(echo "$out" | grep -E '^opt_.*=.+|^flag_.*=1|ERROR' | tr '\n' ' ' | cut -c1-90)"; }
{ hdr; opt n 'type: integer' 'options: 1-10'; opt d 'type: double' 'options: 1e-3,5'
  opt z 'type: integer' 'options: -1,1'; opt m 'type: string' 'multiple: yes' 'options: alpha,beta'
  opt x 'type: string' 'options: alpha,beta'; opt k 'type: double' 'multiple: yes' 'key_desc: x,y'; } > $D/a.py
t "n=- accepted although options: 1-10"                a.py n=-
t "d=0.01 accepted although options: 1e-3,5"          a.py d=0.01
t "z=-50 accepted although options: -1,1"             a.py z=-50
t "multiple: y=al printed unexpanded (single: alpha)"  a.py m=al
t "single:   x=al printed expanded"                    a.py x=al
t "k=1,,3,4,5 accepted with key_desc x,y"             a.py k=1,,3,4,5
t "'-' alone is a silent no-op"                        a.py -
{ hdr; printf '# %%option\n# %% key: a\n# %% description: d\n'; } > $D/b.py
t "unterminated option block accepted"                 b.py a=1
{ hdr; flg a; flg b; opt x 'type: string'; printf '# %%rules\n# %% exclusive: -ab, x\n# %%end\n'; } > $D/c.py
t "rule '-ab' is really '-a': -b x=1 passes"          c.py -b x=1
{ hdr; flg p 'suppress_required: yes'; opt x 'type: string'; opt y 'type: string'; printf '# %%rules\n# %% required: x, y\n# %%end\n'; } > $D/d.py
t "suppress_required flag -p does not suppress rules"  d.py -p
{ hdr; opt x 'type: string'; printf '# %%rules\n# %% exclusive: x, x\n# %%end\n'; } > $D/e.py
t "'exclusive: x, x' rejects x alone"                  e.py x=1
{ hdr; opt x 'type: string' 'answer: first'; opt x 'type: string' 'answer: second'; } > $D/f.py
t "duplicate key x: x=1 never reaches 2nd definition"  f.py x=1
{ hdr; opt _u 'type: string'; opt x 'type: string' 'options: a,b'; } > $D/g.py
t "key _u passes validation but _u=3 goes to first option" g.py _u=3
{ hdr; printf '#  %%option\n#  %% key: e\n#  %% description: d\n#  %%end\n'; } > $D/h.py
t "'#  %option' (2 spaces) silently ignored"           h.py e=1
