"""Explicit source retrieval, cached-text verification and table extraction.

No acquisition occurs during the analytical rebuild. Reviewed extraction registers
are immutable inputs; new readings require explicit accounting/identity review.
"""
from pathlib import Path
import hashlib,json,re,zipfile
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]

def read_source_text(source_id,root=ROOT):
    provenance=pd.read_csv(Path(root)/'data/metadata/cell_provenance.csv',keep_default_na=False)
    index=provenance.loc[provenance.record_type.eq('source_cache_index')]
    item=index.loc[index.source_id.eq(source_id)]
    if len(item)!=1:raise ValueError(f'No unique cached text for {source_id}')
    item=json.loads(item.iloc[0].evidence_json)
    with zipfile.ZipFile(Path(root)/'data/raw/source_texts.zip') as archive:
        content=archive.read(item['member'])
    if hashlib.sha256(content).hexdigest()!=item['sha256']:raise ValueError('Source-text checksum mismatch')
    return content.decode('utf-8')

def retrieve(source_ids,root=ROOT):
    """Optional public retrieval; never replace reviewed text or bypass access controls."""
    import requests
    root=Path(root);manifest=pd.read_csv(root/'data/metadata/sources.csv',keep_default_na=False)
    if not set(source_ids).issubset(manifest.source_id):raise ValueError('Unregistered source')
    destination=root/'data/raw/downloads';destination.mkdir(parents=True,exist_ok=True);results=[]
    for row in manifest.loc[manifest.source_id.isin(source_ids)].itertuples():
        response=requests.get(row.url,timeout=30);response.raise_for_status();content=response.content
        if row.format=='pdf' and not content.startswith(b'%PDF'):raise ValueError('Expected PDF, received a different response')
        digest=hashlib.sha256(content).hexdigest();path=destination/f'{row.source_id}_{digest[:12]}.{row.format}'
        path.write_bytes(content);results.append(dict(source_id=row.source_id,url=row.url,sha256=digest,path=str(path)))
    return results

def cells(line):
    return [x.strip() for x in line.strip().strip("|").split("|")]

def number(text):
    clean = text.replace(",", "").replace("，", "").strip()
    return clean if re.fullmatch(r"-?\d+(?:\.\d+)?", clean) else None

def rows(lines, start, end):
    result=[]
    for i in range(start,min(end,len(lines))):
        line=lines[i]
        if line.lstrip().startswith('|'):result.append((i+1,cells(line)))
        elif re.search(r'\s{2,}-?[\d,]+\.\d{2}',line):
            result.append((i+1,re.split(r'\s{2,}',line.strip())))
    return result

def statement(lines, heading, stop, labels):
    for start, line in enumerate(lines):
        if heading not in line or len(line) > 100:
            continue
        ends = [i for i in range(start + 1, min(len(lines), start + 1000)) if stop in lines[i] and len(lines[i]) < 100]
        end = min(ends) if ends else min(len(lines), start + 350)
        found = {}
        for lineno, row in rows(lines, start, end):
            label = re.sub(r"\s+", "", row[0])
            for variable, accepted in labels.items():
                if (label in accepted or any(label.startswith(a) for a in accepted)) and variable not in found:
                    nums = [n for value in row[1:] if (n := number(value)) is not None]
                    if len(nums)<2 and not lines[lineno-1].lstrip().startswith('|'):
                        nums=[x.replace(',','') for x in re.findall(r'-?\d[\d,]*\.\d{2}(?!\d)',lines[lineno-1])]
                    if nums:
                        found[variable] = dict(line=lineno, label=row[0], values=nums[:2], raw=" | ".join(row))
        if len(found) == len(labels):
            return found
    return {}

def extract(path):
    lines = Path(path).read_text().splitlines()
    result = statement(lines, "合并资产负债表", "母公司资产负债表", {
        "assets_rmb": {"资产总计", "资产合计"}, "liabilities_rmb": {"负债合计"}})
    result.update(statement(lines, "合并利润表", "母公司利润表", {
        "revenue_rmb": {"一、营业总收入", "一、营业收入"}}))
    # Retain all possible R&D / subsidy rows for review. In particular the
    # non-recurring disclosure is not a substitute for total recognized grants.
    result["rd_candidates"] = [dict(line=i + 1, row=cells(line)) for i, line in enumerate(lines)
        if line.startswith("|") and any(x in cells(line)[0] for x in ["研发投入合计", "研发投入金额", "研发投入总额（元）"])][:12]
    if not result['rd_candidates']:
        result['rd_candidates']=[dict(line=i+1,row=re.split(r'\s{2,}',line.strip())) for i,line in enumerate(lines)
            if re.match(r'^\s*(?:研发投入金额（元）|研发投入合计)\s{2,}',line)]
    grants = []
    for i, line in enumerate(lines):
        if "计入当期损益的政府补助" in line and not line.startswith("|") and len(line) < 100:
            grants.append(dict(line=i + 1, context="\n".join(lines[i:i + 26])))
    result["grant_tables"] = grants
    return result
