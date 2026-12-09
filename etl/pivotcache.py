import zipfile
from xml.etree import ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def read_cache(xlsx_path, cache_num):
    """Parse a pivot cache into (fields, rows) where rows are lists of python values."""
    z = zipfile.ZipFile(xlsx_path)
    d = ET.fromstring(z.read(f'xl/pivotCache/pivotCacheDefinition{cache_num}.xml'))
    fields, shared = [], []
    for cf in d.findall('m:cacheFields/m:cacheField', NS):
        fields.append(cf.get('name'))
        items = []
        si = cf.find('m:sharedItems', NS)
        if si is not None:
            for it in si:
                tag = it.tag.split('}')[1]
                if tag == 's':
                    items.append(it.get('v'))
                elif tag == 'n':
                    items.append(float(it.get('v')))
                elif tag == 'b':
                    items.append(it.get('v') in ('1', 'true'))
                elif tag == 'd':
                    items.append(it.get('v'))
                elif tag == 'm':
                    items.append(None)
                elif tag == 'e':
                    items.append(it.get('v'))
        shared.append(items)
    rows = []
    r = ET.fromstring(z.read(f'xl/pivotCache/pivotCacheRecords{cache_num}.xml'))
    for rec in r.findall('m:r', NS):
        vals, i = [], 0
        for el in rec:
            tag = el.tag.split('}')[1]
            if tag == 'x':
                vals.append(shared[i][int(el.get('v'))])
            elif tag == 'n':
                vals.append(float(el.get('v')))
            elif tag == 's':
                vals.append(el.get('v'))
            elif tag == 'b':
                vals.append(el.get('v') in ('1', 'true'))
            elif tag == 'm':
                vals.append(None)
            elif tag == 'e':
                vals.append(el.get('v'))
            elif tag == 'd':
                vals.append(el.get('v'))
            else:
                vals.append(None)
            i += 1
        rows.append(vals)
    return fields, rows
