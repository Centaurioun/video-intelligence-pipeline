from dataclasses import dataclass,field
from gate3.evidence import is_verifier_produced,may_consume_for_pass
@dataclass(frozen=True)
class QCReport:
    report_id:str;artifact_id:str;qc_scope:str;checks:list=field(default_factory=list);supporting_evidence_refs:list=field(default_factory=list);verifier_attestation:dict|None=None;verifier_attestation_ref:str|None=None;support_records:dict=field(default_factory=dict);source_content_digest:str|None=None
    def __post_init__(self):
        if self.qc_scope not in ("technical","editorial"):raise ValueError("bad qc_scope")
        for c in self.checks:
            if c.get("result") not in ("PASS","FAIL","NOT_RUN"):raise ValueError("bad result")
            if c.get("evidence_class") not in ("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"):raise ValueError("bad evidence class")
            if self.qc_scope=="technical" and c.get("evidence_class")!="MEASURED":raise ValueError("technical qc must measured")
        if is_verifier_produced(self.verifier_attestation):object.__setattr__(self,"verifier_attestation_ref",self.verifier_attestation["attestation_id"])
    def _consumed_digest(self):
        """The digest every consumed support item must be admissible under.

        R-02.b: the explicit source_content_digest wins, else the attestation's named_input_digest;
        an explicit digest that CONTRADICTS the attestation is itself blocking.
        """
        att=self.verifier_attestation
        named=att.get("named_input_digest") if isinstance(att,dict) else None
        if self.source_content_digest is not None and named is not None and self.source_content_digest!=named:
            return None,"QC_SOURCE_DIGEST_CONTRADICTS_ATTESTATION"
        if self.source_content_digest is not None:return self.source_content_digest,None
        return named,None
    @property
    def status(self):
        if self.qc_scope=="editorial":return "BLOCKED"
        if not self.checks:return "DRAFT"
        if not all(c.get("result")=="PASS" for c in self.checks):return "REVISE"
        if not is_verifier_produced(self.verifier_attestation):return "BLOCKED"
        if self.verifier_attestation["agreement"]!="AGREE" or self.verifier_attestation["independent_of_producer"] is not True:return "BLOCKED"
        # FR-14: EVERY deterministic support item consumed for a technical PASS must be independently
        # admissibly verified. The previous set-intersection test let one covered subject carry
        # unlimited unverified supports, so it is REPLACED (never kept as a fallback).
        refs=list(self.supporting_evidence_refs)
        if not refs:return "BLOCKED"
        digest,err=self._consumed_digest()
        if err is not None or digest is None:return "BLOCKED"
        for ref in refs:
            record=self.support_records.get(ref)
            if not isinstance(record,dict):return "BLOCKED"
            if not may_consume_for_pass(record,self.verifier_attestation,source_content_digest=digest):return "BLOCKED"
        return "PASS"
    def to_record(self):
        # A.9 does not declare support_records/source_content_digest (R-09.a): they are status
        # derivation inputs only and must NOT be persisted into the record.
        r={"report_id":self.report_id,"artifact_id":self.artifact_id,"qc_scope":self.qc_scope,"edit_qc_status":self.status,"checks":[dict(c) for c in self.checks],"supporting_evidence_refs":list(self.supporting_evidence_refs)}
        if self.verifier_attestation_ref:r["verifier_attestation_ref"]=self.verifier_attestation_ref
        return r
def bare_pass_is_insufficient(r):return r.get("edit_qc_status")=="PASS" and not (r.get("qc_scope") and r.get("supporting_evidence_refs"))
