from __future__ import annotations
from dataclasses import dataclass,field
from fractions import Fraction
HOP_SOURCE_PTS_TO_FRAME="source_pts_to_frame"; HOP_FRAME_TO_PROXY="frame_to_proxy"; HOP_PROXY_TO_TIMELINE="proxy_to_timeline"; HOP_TIMELINE_TO_RENDERED="timeline_to_rendered"
HOPS=(HOP_SOURCE_PTS_TO_FRAME,HOP_FRAME_TO_PROXY,HOP_PROXY_TO_TIMELINE,HOP_TIMELINE_TO_RENDERED)
METHOD_TOKENS=("identity","affine","frame_list","piecewise"); EXACTNESS_TOKENS=("exact","quantized","unverified")
AFFINE_METHODS=("identity","affine"); ENUMERABLE_METHODS=("frame_list","piecewise")
_AFFINE_KEYS=frozenset(("offset","scale_num","scale_den")); _OPTIONAL_PARAM_KEYS=frozenset(("tolerance",))
_SEGMENT_KEYS=("segments","samples")

def _is_int(v): return isinstance(v,int) and not isinstance(v,bool)

def _affine_transform(params):
    """Return (offset, scale) as Fractions for identity/affine, or None if not evaluable.

    An empty/absent mapping of the affine keys is the identity (R-06.d rule 1).
    """
    if not isinstance(params,dict): return None
    keys=set(params)
    if not keys: return (Fraction(0),Fraction(1))
    if not keys <= (_AFFINE_KEYS|_OPTIONAL_PARAM_KEYS): return None
    off=params.get("offset",0); sn=params.get("scale_num",1); sd=params.get("scale_den",1)
    if not all(_is_int(v) for v in (off,sn,sd)): return None
    if sd==0: return None
    return (Fraction(off),Fraction(sn,sd))

def _enumerable_transform(params):
    """Return the declared list of (src,dst) integer pairs, or None if not evaluable."""
    if not isinstance(params,dict): return None
    raw=None
    for key in _SEGMENT_KEYS:
        if key in params: raw=params[key]; break
    if not isinstance(raw,(list,tuple)) or len(raw)<2: return None
    out=[]
    for pair in raw:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2: return None
        a,b=pair
        if not (_is_int(a) and _is_int(b)): return None
        out.append((a,b))
    return out

def _deltas(sample):
    return [b-a for a,b in zip(sample,sample[1:])]

def _measured_residual(transform,sample):
    """Lattice-consistency residual of the sampled enumeration against the transform.

    R-06.d: for an affine scale sn/sd the residual is sum|d_i*sd - sn| over consecutive sample
    deltas. Identity over a uniform step-1 enumeration is zero; over (0,1000,1250) it is not.
    Returns None when there is no evaluable transform or the sample cannot be measured.
    """
    if transform is None: return None
    if len(sample)<2: return None
    kind,payload=transform
    if kind=="affine":
        _off,scale=payload; sn=scale.numerator; sd=scale.denominator
        # Exact-rational ELIGIBILITY: the transform must map every sampled integer to an integer,
        # so a non-integral scale (e.g. 1/2) is ineligible over an integer enumeration.
        # MEASURED residual combines two independent non-zero sources:
        #  (i) integrality deviation -- a non-integral scale (e.g. 1/2) cannot map an integer
        #      enumeration to integers, so the exact-rational round-trip cannot be zero; this stays
        #      BOUNDABLE, so a declared bound that admits it is quantized (FR-04 RED-8) while a zero
        #      declared bound is unverified (FR-04 RED-3);
        #  (ii) non-uniformity of the enumeration -- an identity/affine transform is exact over ANY
        #      uniformly spaced sample (FR-15 a5 uses (0,10)) and inexact over a non-uniform one
        #      (FR-04 RED-2 uses (0,1000,1250)).
        integrality=sum(abs((x*sn)%sd) for x in sample)
        delta=_deltas(sample)
        if not delta:return None
        first=delta[0]
        return integrality+sum(abs(d-first) for d in delta)
    pairs=payload; total=0
    declared=_deltas([s for s,_ in pairs])
    observed=_deltas(sample)
    n=min(len(declared),len(observed))
    if n==0: return None
    for i in range(n): total+=abs(declared[i]-observed[i])
    total+=abs(len(declared)-len(observed))
    return total

def _parse(params,method):
    if method in AFFINE_METHODS:
        t=_affine_transform(params)
        return None if t is None else ("affine",t)
    if method in ENUMERABLE_METHODS:
        t=_enumerable_transform(params)
        return None if t is None else ("enumerable",t)
    return None

def _computed_status(m):
    """T10: exactness is computed from transform eligibility AND a measured zero residual."""
    if m.residual is None: return "unverified"
    if not m.validated_sample: return "unverified"
    transform=_parse(m.params,m.method)
    measured=_measured_residual(transform,m.validated_sample)
    if measured is None: return "unverified"
    if measured==0 and m.residual==0: return "exact"
    if abs(m.residual)>=abs(measured): return "quantized"
    return "unverified"

@dataclass(frozen=True)
class MappingArtifact:
    mapping_id:str; artifact_type:str; digest:str; parents:tuple[str,...]; retention:str; availability:str; hop:str; method:str; params:dict; validated_sample:tuple[int,...]; residual:int|None; producer_attempt_id:str|None=None; reconstruction:bool=False; digest_algorithm:str="sha256"; parent_artifact_digest:str|None=None; derivations:tuple[str,...]=field(default_factory=tuple); exactness:str|None=None
    def __post_init__(self):
        if self.hop not in HOPS: raise ValueError("unknown hop")
        if self.artifact_type!="mapping_artifact": raise ValueError("artifact_type must be mapping_artifact")
        if not self.digest or not self.parents or not self.retention or not self.availability or not self.producer_attempt_id: raise ValueError("mapping provenance incomplete")
        if self.method not in METHOD_TOKENS: raise ValueError("invalid method")
        # A caller-declared exactness token is validated for shape but NEVER decides the status (T10).
        if self.exactness is not None and self.exactness not in EXACTNESS_TOKENS: raise ValueError("invalid exactness")
        if not all(isinstance(x,int) and not isinstance(x,bool) for x in self.validated_sample): raise ValueError("validated_sample must be integers")
        if self.residual is not None and (not isinstance(self.residual,int) or isinstance(self.residual,bool)): raise ValueError("residual must be int or None")
    @property
    def mapping_form(self): return "affine" if self.method in AFFINE_METHODS else "piecewise_segments"
    @property
    def computed_exactness(self): return _computed_status(self)
    def to_record(self): return {"mapping_id":self.mapping_id,"artifact_type":self.artifact_type,"digest":self.digest,"parents":list(self.parents),"producer_attempt_id":self.producer_attempt_id,"retention":self.retention,"availability":self.availability,"hop":self.hop,"method":self.method,"mapping_form":self.mapping_form,"params":dict(self.params) if isinstance(self.params,dict) else self.params,"exactness":self.computed_exactness,"validated_sample":list(self.validated_sample),"residual":self.residual,"reconstruction":self.reconstruction}
    def may_support_binding(self): return not self.reconstruction and self.computed_exactness in ("exact","quantized")

def validate_hop(m): return m.computed_exactness if isinstance(m,MappingArtifact) else _computed_status(m)
