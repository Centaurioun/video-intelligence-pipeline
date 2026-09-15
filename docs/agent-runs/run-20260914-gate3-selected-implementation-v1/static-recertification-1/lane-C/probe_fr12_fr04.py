import sys
sys.path.insert(0,"src")
from gate3.relations import determine_relations,_mapping_proof
from gate3.mapping import MappingArtifact,validate_hop,HOP_FRAME_TO_PROXY
# mapping whose T10 computed status is "unverified" (non-uniform sample, declared residual below measured)
art=MappingArtifact("map-u","mapping_artifact","d",("p",),"RETAIN","AVAILABLE",HOP_FRAME_TO_PROXY,
                    "identity",{},(0,1000,1250),1,"att")
print("FR-04 computed_exactness:",art.computed_exactness)
print("FR-04 may_support_binding:",art.may_support_binding())
rec=art.to_record()
print("FR-12 _mapping_proof accepts it as licensing:",_mapping_proof(rec) is not None)
a={"assertion_id":"a","start":0,"end":10,"source_revision_id":"revA","stream_index":0,"time_domain":"source_frame","time_base":(1,30000)}
b={"assertion_id":"b","start":0,"end":10,"source_revision_id":"revA","stream_index":0,"time_domain":"proxy_time","time_base":(1,1000)}
out=determine_relations([a,b],mappings=[rec])
print("FR-12 relations with an FR-04-'unverified' mapping:",out["relations"])
# and a bare caller-declared dict with no mapping authority fields at all
bare={"mapping_id":"m","reconstruction":False,"residual":0,"validated_sample":[0]}
out2=determine_relations([a,b],mappings=[bare])
print("FR-12 relations with a bare caller dict:",out2["relations"])
