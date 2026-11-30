import csv, random, sys
from datetime import date
out = sys.argv[1]
r = random.Random(1)
def add_months(y, m, k):
    t = y*12 + m-1 + k
    return t//12, t%12+1
tx, cust = [], []
cid = 0
for k in range(12):
    y, m = add_months(2025, 7, k)
    for _ in range(60):
        cid += 1
        seg = r.choice(["A","B","C"])
        ret = {"A":0.92,"B":0.85,"C":0.7}[seg]
        arpa = {"A":100,"B":60,"C":30}[seg]
        life, alive = 0, True
        while True:
            yy, mm = add_months(y, m, life)
            if (yy, mm) > (2026, 6): break
            tx.append((f"c{cid}", date(yy, mm, r.randint(1,28)).isoformat(), round(arpa*r.uniform(.8,1.2),2), seg))
            if r.random() > ret: alive = False; break
            life += 1
        cust.append((f"c{cid}", seg, life+1, sum(t[2] for t in tx if t[0]==f"c{cid}"),
                     sum(t[2] for t in tx if t[0]==f"c{cid}")*{"A":.2,"B":.3,"C":.6}[seg],
                     {"A":300,"B":200,"C":150}[seg], 0 if alive else 1))
with open(out+"/tx.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["customer_id","date","revenue","segment"]); w.writerows(tx)
with open(out+"/cust.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["customer_id","segment","months_active","revenue","cost_to_serve","acquisition_cost","churned"]); w.writerows(cust)
