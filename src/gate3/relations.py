def determine_relations(records):
    relations=[]
    for i,a in enumerate(records):
        for b in records[i+1:]:
            same=a["start"]==b["start"] and a["end"]==b["end"]
            overlap=a["start"]<b["end"] and b["start"]<a["end"]
            if same: relations.append({"relation":"DUPLICATE","subjects":[a["assertion_id"],b["assertion_id"]],"carrier":"match_relation"})
            elif overlap: relations.append({"relation":"OVERLAP","subjects":[a["assertion_id"],b["assertion_id"]],"carrier":"match_relation"})
    return {"candidates":list(records),"relations":relations,"determination":"RELATIONS_RECORDED" if relations else "NONE_DETECTED"}
