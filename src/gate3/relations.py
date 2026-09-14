"""Typed Match comparability: a numeric coincidence is not a Match without a comparable space.

FR-12: numerically equal intervals in incompatible coordinate spaces must not become Match
relations without a validated mapping proof. Records that declare NO coordinate metadata share a
single legacy comparable space, so metadata-absent callers keep their previous behaviour.
"""
from __future__ import annotations
import json

SPACE_KEYS=("source_revision_id","stream_index","time_domain","time_base","time_base_or_rate")
NON_COMPARABILITY_TOKEN="NO_DETERMINATION"


def coordinate_space_key(record):
    """Typed coordinate-space identity of a record (``"legacy"`` when it declares no metadata)."""
    parts=[]
    for key in SPACE_KEYS:
        value=record.get(key)
        if value is None:continue
        if isinstance(value,(dict,list,tuple)):
            value=json.dumps(value,sort_keys=True,default=str)
        parts.append(f"{key}={value}")
    return "|".join(parts) if parts else "legacy"


def _mapping_proof(m):
    """A validated mapping artifact record may license a cross-space comparison."""
    if not isinstance(m,dict):return None
    if m.get("reconstruction") is not False:return None
    if m.get("residual") is None:return None
    if not m.get("validated_sample"):return None
    ref=m.get("mapping_artifact_ref") or m.get("mapping_id")
    if not isinstance(ref,str) or not ref.strip():return None
    return {"mapping_artifact_ref":ref,"mapping_id":m.get("mapping_id",ref)}


def _licensing_proof(a,b,mappings):
    ka=coordinate_space_key(a);kb=coordinate_space_key(b)
    if ka==kb:return ka
    for m in mappings or ():
        proof=_mapping_proof(m)
        if proof is None:continue
        return proof
    return None


def determine_relations(records,mappings=None):
    records=list(records);mappings=list(mappings or ())
    relations=[];non_comparable=False
    for i,a in enumerate(records):
        for b in records[i+1:]:
            proof=_licensing_proof(a,b,mappings)
            if proof is None:
                # No comparable space and no validated mapping: record non-comparability, never a Match.
                non_comparable=True
                continue
            same=a["start"]==b["start"] and a["end"]==b["end"]
            overlap=a["start"]<b["end"] and b["start"]<a["end"]
            if same:relations.append({"relation":"DUPLICATE","subjects":[a["assertion_id"],b["assertion_id"]],"carrier":"match_relation","coordinate_space":proof})
            elif overlap:relations.append({"relation":"OVERLAP","subjects":[a["assertion_id"],b["assertion_id"]],"carrier":"match_relation","coordinate_space":proof})
    if relations:determination="RELATIONS_RECORDED"
    elif non_comparable:determination=NON_COMPARABILITY_TOKEN
    else:determination="NONE_DETECTED"
    return {"candidates":records,"relations":relations,"determination":determination}
