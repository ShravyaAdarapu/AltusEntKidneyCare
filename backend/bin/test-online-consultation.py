"""Online consultation bookings. Isolated test database only, same setup as test-permissions.py."""
import urllib.request,urllib.error,http.cookiejar,json,uuid,datetime,os
BASE=os.environ.get('ALTUS_TEST_BASE','http://127.0.0.1:8094')+'/api/index.php?action='
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(op,action,body=None,token=''):
 req=urllib.request.Request(BASE+action,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','X-CSRF-Token':token})
 try:
  with op.open(req,timeout=20) as r:return r.status,json.load(r)
 except urllib.error.HTTPError as e:return e.code,json.load(e)
public=client();code,boot=call(public,'bootstrap');assert code==200,(code,boot)
token=boot['csrf'];day=datetime.date.fromisoformat(boot['today'])+datetime.timedelta(days=45)
while day.weekday()==6:day+=datetime.timedelta(days=1)
date=day.isoformat();tag='OnlineTest-'+uuid.uuid4().hex[:8]
free=[s['minute'] for s in call(public,'availability&doctor=mounika&date='+date)[1]['slots']]
def body(minute,**extra):return dict(name=tag,phone='9999999999',age=30,doctor='mounika',date=date,minute=minute,visit='First consultation',message='',request_key=str(uuid.uuid4()),**extra)
desk=client();_,b=call(desk,'bootstrap');code,login=call(desk,'login',dict(username='testdesk',password='Altus-local-test-only!'),b['csrf']);assert code==200,(code,login)
staff=login['csrf'];f={'from':date,'to':date,'doctor':'','status':'','search':tag,'page':1}
if not boot['online_available']:
 # Database without add-online-consultation.sql: in-clinic booking and the desk must keep working.
 assert call(public,'book',body(free[0],mode='online'),token)[0]==503
 assert call(public,'book',body(free[0],mode='clinic'),token)[0]==201
 rows=call(desk,'admin-list',f,staff)[1]['appointments'];assert [r['consultation_mode'] for r in rows]==['clinic'],rows
 assert call(desk,'admin-data&date='+date)[0]==200
 assert len(call(desk,'admin-history',dict(name=tag,phone='9999999999'),staff)[1]['visits'])==1
 print('PASS: database not updated yet; online is refused, in-clinic booking and the clinic desk still work.')
 raise SystemExit
online=body(free[0],mode='online',consultation_fee=1)
code,saved=call(public,'book',online,token);assert code==201 and saved['mode']=='online',(code,saved)
again=call(public,'book',online,token)[1];assert again['reference']==saved['reference'] and again['mode']=='online',again
assert call(public,'book',{**online,'mode':'clinic'},token)[0]==409
# The doctor cannot be booked in the clinic and online at the same time.
assert call(public,'book',body(free[0],mode='clinic'),token)[0]==409
# Pages cached before this change send no mode and stay in-clinic.
code,old=call(public,'book',body(free[1]),token);assert code==201 and old['mode']=='clinic',(code,old)
assert call(public,'book',body(free[2],mode='phone'),token)[0]==422
assert call(desk,'admin-create',body(free[2],mode='online'),staff)[0]==201
rows=call(desk,'admin-list',f,staff)[1]['appointments']
assert [(r['consultation_mode'],r['consultation_fee'] and int(r['consultation_fee'])) for r in rows]==[('online',1000),('clinic',None),('online',1000)],rows
assert call(desk,'admin-list',{**f,'mode':'online'},staff)[1]['total']==2
assert call(desk,'admin-list',{**f,'mode':'clinic'},staff)[1]['total']==1
assert call(desk,'admin-list',{**f,'mode':'other'},staff)[0]==422
assert {v['consultation_mode'] for v in call(desk,'admin-history',dict(name=tag,phone='9999999999'),staff)[1]['visits']}=={'online','clinic'}
assert any(a['consultation_mode']=='online' for a in call(desk,'admin-data&date='+date)[1]['appointments'])
print('PASS: online booking, server-set fee, idempotency, shared slots, in-clinic default, validation, reception create, filters and history.')
