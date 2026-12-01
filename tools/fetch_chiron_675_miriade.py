#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Explicit one-request IMCCE Miriade 675 research probe; never auto-run."""
import argparse
import hashlib
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from audit_compact_overlaps import parsed
from audit_chiron_675_models import EPOCHS as COARSE, miriade
from audit_chiron_675_refined import EPOCHS as REFINED

ENDPOINT='https://ssp.imcce.fr/webservices/miriade/api/ephemcc.php'


def request_url(source,grid):
    if source not in ('ASTORB','MPCORB','Sun') or grid not in ('coarse','refined') or (source=='Sun' and grid!='coarse'):
        raise ValueError('unsupported source or grid')
    start,count,step=('1967598.5','9','12h') if grid=='coarse' else ('1967599.0','13','3h')
    params={'-name':'p:Sun' if source=='Sun' else 'a:2060','-ep':start,'-nbd':count,'-step':step,
            '-tscale':'TT','-observer':'500','-theory':'DE431','-teph':'2','-tcoor':'1',
            '-rplane':'2','-mime':'json','-output':'--jd','-from':'VirgoStars'}
    if source!='Sun':params['-oscelem']=source
    return ENDPOINT+'?'+urlencode(params)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',choices=('ASTORB','MPCORB','Sun'),required=True)
    p.add_argument('--grid',choices=('coarse','refined'),required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    url=request_url(a.source,a.grid)
    if a.output.exists():raise ValueError('output already exists')
    with urlopen(url,timeout=180) as response:raw=response.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError('response exceeds size limit')
    payload=parsed(raw)
    miriade(payload,'Sun' if a.source=='Sun' else 'Chiron',None if a.source=='Sun' else a.source,
            COARSE if a.grid=='coarse' else REFINED)
    with a.output.open('xb') as f:f.write(raw)
    print('response SHA-256',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':main()
