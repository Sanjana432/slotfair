from contextlib import closing
from queue_db import connect, offer, reply


def initialize(db):
    db.executemany("INSERT INTO slots VALUES (?,?,?)", [("S-21","Review",60),("S-22","Review",70)])
    db.executemany("INSERT INTO requests VALUES (?,?,?,?,?)", [
        ("R-101","Review",65,100,0), ("R-102","Review",45,100,2),
        ("R-103","Review",40,100,5), ("R-104","New visit",0,100,1),
    ])


def run(inputs):
    timeout = int(inputs.get("timeout","10"))
    mode = inputs.get("response")
    if mode not in ("early","late","decline"):
        raise ValueError("Choose a response scenario.")
    with closing(connect(":memory:")) as db:
        initialize(db)
        first, request, deadline = offer(db,"S-21",10,timeout)
        now = 18 if mode != "late" else 25
        reply(db,first,request,now,mode != "decline")
        second = offer(db,"S-21",now,timeout)
        if second and second[0] != first:
            reply(db,second[0],second[1],now,True)
        third = offer(db,"S-22",now,timeout)
        if third:
            reply(db,third[0],third[1],now,True)
        rows = db.execute("SELECT slot, request, deadline, state FROM offers ORDER BY id").fetchall()
    booked = sum(row[-1] == "Booked" for row in rows)
    return {
        "summary":"Requests are offered eligible slots in arrival order. An offer expires at its deadline.",
        "metrics":[["Slots booked",booked],["First invite deadline",f"t+{deadline} min"],["Offer history rows",len(rows)]],
        "chart":{"title":"Offer deadlines in the replay (minutes)","points":[
            {"label":row[1],"value":row[2],"detail":f"{row[0]} · {row[1]} · {row[3]}"} for row in rows]},
        "table":{"title":"Offer audit trail","columns":["Slot","Request","Deadline (min)","State"],"rows":rows},
    }
