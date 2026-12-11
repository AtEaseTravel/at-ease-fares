import re,json,subprocess,datetime,sys,os,time
os.environ['TZ']='America/New_York'; time.tzset()
wins=[]
d=datetime.date.today().replace(day=1)
for i in range(30):  # monthly windows ~2.5 years (covers newly opened seasons)
    s=d; n=(d.replace(day=28)+datetime.timedelta(days=4)).replace(day=1); e=n-datetime.timedelta(days=1)
    wins.append((s,e)); d=n
fares={}
for s,e in wins:
    u=f"https://www.virginvoyages.com/book/voyage-planner/find-a-voyage?cabins=1&currencyCode=USD&fromDate={s}&toDate={e}"
    h=subprocess.run(['curl','-sL','--max-time','60','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
    h=h.replace('\\\\\\"','"').replace('\\"','"')
    c=0
    for m in re.finditer(r'\{"id":"([A-Z]{2}\d{6}[0-9A-Z]+)","packageCode":"([0-9A-Z]+)","startDate":"?(\d{4}-\d\d-\d\d)[^{]{0,400}?"startingPrice":\{"amount":(\d+)',h):
        vid,pkg,sd,amt=m.groups(); k=vid[:8]; pp=round(int(amt)/2)
        if not (str(s)<=sd<=str(e)): continue
        c+=1
        if k not in fares or pp<fares[k]['pp']: fares[k]={'id':vid,'pkg':pkg,'pp':pp}
    print(s,c,file=sys.stderr)
out={'updated':datetime.date.today().isoformat(),'source':'virginvoyages.com find-a-voyage, starting fare per Sailor based on two sharing, incl. taxes and fees','count':len(fares),'fares':dict(sorted(fares.items()))}
json.dump(out,open(sys.argv[1] if len(sys.argv)>1 else 'fares.json','w'),separators=(',',':'))
print(len(fares))
