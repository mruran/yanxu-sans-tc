"""Freeze an already verified Fangxu or Yanxu TrueType variable font."""
from io import BytesIO
import json
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

BANNED = {'fvar', 'gvar', 'avar', 'HVAR', 'VVAR', 'MVAR', 'cvar', 'CFF2', 'VARC'}
IDENTITY = {1, 2, 3, 4, 6, 16, 17, 18, 20, 21, 22, 25}


def repertoire(font):
    cmap = {cp: font.getGlyphID(g) for cp, g in font.getBestCmap().items()}
    uvs = {(cp, sel): None if g is None else font.getGlyphID(g)
           for t in font['cmap'].tables if t.format == 14
           for sel, pairs in t.uvsDict.items() for cp, g in pairs}
    return len(font.getGlyphOrder()), cmap, uvs


def notices(font):
    return {(n.platformID,n.platEncID,n.langID,n.nameID,n.toUnicode())
            for n in font['name'].names if n.nameID in (0, 13, 14)}


def convert(source_path, output_path, target, coords_json):
    coords = json.loads(coords_json)
    if target == 'fangxu':
        en, tc, ps_stem = 'Fangxu Serif TC', '方序宋體', 'FangxuSerifTC'
        order = ('wght',)
    elif target in ('N', 'F'):
        en, tc, ps_stem = f'Yanxu Sans TC {target}', f'岩序黑體 {target}', f'YanxuSansTC{target}'
        order = ('wght', 'wdth', 'IDSP')
    else:
        raise ValueError('Unknown source face')
    if set(coords) != set(order) or any(type(coords[k]) is not int for k in order):
        raise ValueError('Expected a complete set of integer axes')
    with TTFont(source_path, recalcTimestamp=False) as font:
        if 'glyf' not in font or 'fvar' not in font:
            raise ValueError('Expected a full TrueType variable font')
        axes = {a.axisTag:a for a in font['fvar'].axes}
        if set(axes) != set(order) or any(not axes[k].minValue <= coords[k] <= axes[k].maxValue for k in order):
            raise ValueError('Axis coordinates outside the source range')
        keep = repertoire(font)
        rights = notices(font)
        instantiateVariableFont(font, coords, inplace=True)
        for tag in ('STAT','DSIG'):
            if tag in font:
                del font[tag]
        tag_text = ''.join(k[0].upper()+str(coords[k]) for k in order) if len(order)==1 else (
            f"W{coords['wght']}-D{coords['wdth']}-I{coords['IDSP']}")
        ps = ps_stem+'Custom-'+tag_text
        name = font['name']
        name.names = [n for n in name.names if n.nameID not in IDENTITY]
        for language, family in ((0x409,en+' Custom '+tag_text),(0x404,tc+' 自訂 '+tag_text)):
            for k,value in {1:family,2:'Regular',3:ps+'-1',4:family,6:ps,16:family,17:'Regular'}.items():
                name.setName(value,k,3,1,language)
        os2 = font['OS/2']
        os2.usWeightClass = coords['wght']
        widths = (50, 62.5, 75, 87.5, 100, 112.5, 125, 150, 200)
        os2.usWidthClass = min(range(1,10),key=lambda n:abs(widths[n-1]-coords.get('wdth',100)))
        os2.fsSelection = (os2.fsSelection & ~(1|32|64|512)) | 64
        font['head'].macStyle &= ~3
        font.save(output_path)
    with TTFont(output_path) as result:
        if 'glyf' not in result or BANNED & set(result.keys()):
            raise ValueError('Output still has variable data')
        if repertoire(result) != keep or notices(result) != rights or result['name'].getDebugName(6)!=ps:
            raise ValueError('Coverage, attribution or unique naming check failed')
    return json.dumps({'name':ps+'.ttf','glyphs':keep[0],'codepoints':len(keep[1]),'uvs':len(keep[2])})


def pack(font_path, license_path, zip_path, result_json):
    from zipfile import ZipFile, ZIP_DEFLATED
    data = json.loads(result_json)
    with ZipFile(zip_path, 'w', ZIP_DEFLATED, compresslevel=1) as archive:
        archive.write(font_path, data['name'])
        archive.write(license_path, 'OFL.txt')
