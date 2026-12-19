"""Calculate SUS only from actual completed questionnaires, no imputation."""
import csv
import sys

def score(answers):
    if len(answers)!=10 or any(type(x) is not int or x not in range(1,6) for x in answers):
        raise ValueError("Потрібно рівно 10 відповідей 1–5.")
    return 2.5*sum(x-1 if i%2==0 else 5-x for i,x in enumerate(answers))

if __name__=="__main__":
    with open(sys.argv[1],encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    scores=[]
    for row in rows:
        vals=[row[f"Q{i}"] for i in range(1,11)]
        if not all(vals): continue
        scores.append(score([int(v) for v in vals]))
        print(row["participant"],scores[-1])
    print("n =",len(scores),"mean =",sum(scores)/len(scores) if scores else "N/A")
