"""Patient confirmation emails. Isolated test database only, same setup as test-online-consultation.py.
Starts its own mail server on port 33325; nothing leaves this computer."""
import urllib.request,urllib.error,http.cookiejar,json,uuid,datetime,os,socketserver,threading,email,email.policy
BASE=os.environ.get('ALTUS_TEST_BASE','http://127.0.0.1:8094')+'/api/index.php?action='
inbox=[];notices=[]
class Mail(socketserver.StreamRequestHandler):
 def handle(self):
  say=lambda line:self.wfile.write(line.encode()+b'\r\n')
  say('220 test')
  while line:=self.rfile.readline():
   word=line.split()[0].upper() if line.split() else b''
   if word==b'EHLO':say('250-test');say('250 8BITMIME')
   elif word==b'DATA':
    say('354 go');data=b''
    while (part:=self.rfile.readline())!=b'.\r\n':data+=part[1:] if part.startswith(b'..') else part
    mail=email.message_from_bytes(data,policy=email.policy.default);(notices if mail['To']=='inbox@altus.test' else inbox).append(mail);say('250 saved')
   elif word==b'QUIT':say('221 bye');return
   else:say('250 ok')
class Server(socketserver.ThreadingTCPServer):allow_reuse_address=True;daemon_threads=True
def start():
 server=Server(('127.0.0.1',33325),Mail);threading.Thread(target=server.serve_forever,daemon=True).start();return server
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(op,action,body=None,token=''):
 req=urllib.request.Request(BASE+action,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','X-CSRF-Token':token})
 try:
  with op.open(req,timeout=20) as r:return r.status,json.load(r)
 except urllib.error.HTTPError as e:return e.code,json.load(e)
server=start()
public=client();code,boot=call(public,'bootstrap');assert code==200,(code,boot)
token=boot['csrf'];day=datetime.date.fromisoformat(boot['today'])+datetime.timedelta(days=50)
while day.weekday()==6:day+=datetime.timedelta(days=1)
date=day.isoformat();tag='EmailTest '+''.join(chr(97+b%26) for b in uuid.uuid4().bytes[:6]);to=uuid.uuid4().hex[:8]+'@patient.test'
free=[s['minute'] for s in call(public,'availability&doctor=mounika&date='+date)[1]['slots']]
def body(minute,**extra):return {**dict(name=tag,phone='9999999999',age=30,doctor='mounika',date=date,minute=minute,visit='First consultation',message='Private concern',request_key=str(uuid.uuid4()),email=to),**extra}
def parts(mail):return mail.get_body(('plain',)).get_content(),mail.get_body(('html',)).get_content()

first=body(free[0]);code,saved=call(public,'book',first,token);assert code==201 and saved['emailed'] is True and 'email_job' not in saved,(code,saved)
assert len(inbox)==1 and inbox[0]['To']==to and 'desk@altus.test' in inbox[0]['From'] and 'reply@altus.test' in inbox[0]['Reply-To'],inbox
for text in parts(inbox[0]):
 for wanted in [tag,saved['reference'],'Dr. T. Mounika Rao','In-clinic visit',f'{day:%A}, {day.day} {day:%B %Y}','6:00 PM IST','99668 81811']:assert wanted in text,(wanted,text)
 assert 'Private concern' not in text,text
assert call(public,'book',first,token)[1]['reference']==saved['reference'] and len(inbox)==1
assert call(public,'book',{**first,'email':'other@patient.test'},token)[0]==409
# The booking email asks for the exact fee and carries the QR code.
def qr(mail):return [p.get_payload(decode=True) for p in mail.walk() if p.get_content_type()=='image/png']
assert inbox[0]['Subject']=='Your appointment booking: Ref. '+saved['reference'] and all('In-clinic visit: ₹1,000 | Online consultation: ₹1,500' in text and '(ENT Care)' in text for text in parts(inbox[0]))
assert saved['payment_requested'] is True and '₹1,000' in parts(inbox[0])[0] and 'clinic.test@okbank' in parts(inbox[0])[1] and 'cid:upi-qr' in parts(inbox[0])[1]
try:
 import cv2,numpy
 link,_,_=cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(numpy.frombuffer(qr(inbox[0])[0],numpy.uint8),0))
 assert link=='upi://pay?pa=clinic.test@okbank&pn=Altus%20Test%20%26%20Clinic&am=1000.00&cu=INR&tn='+saved['reference'],link
except ImportError:assert qr(inbox[0])[0].startswith(b'\x89PNG');print('QR not decoded: opencv-python-headless is not installed.')
for bad in ['no-at-sign','a@b','x@y.test\r\nBcc: z@y.test',5]:assert call(public,'book',body(free[1],email=bad),token)[0]==422,bad
# A page cached before this change sends no email address.
code,plain=call(public,'book',body(free[1],email=''),token);assert code==201 and plain['emailed'] is False and len(inbox)==1,(code,plain)

# The clinic is told about website bookings, once each, even when the patient gave no email.
assert len(notices)==2 and tag in notices[0]['Subject'] and notices[0]['Reply-To']==to and notices[1]['Reply-To'] is None,notices
for text in parts(notices[0]):
 for wanted in [tag,'9999999999',to,saved['reference'],'6:00 PM IST','/admin/reception']:assert wanted in text,(wanted,text)
 assert 'Private concern' not in text,text
enquiry=dict(name='Win a prize at spam.example',phone='9999999999',email=to,message='Private question',request_key=str(uuid.uuid4()))
code,asked=call(public,'contact',enquiry,token);assert code==201 and asked['emailed'] is True,(code,asked)
for text in parts(inbox[1]):assert asked['reference'] in text and 'spam.example' not in text and 'Private question' not in text,text
assert call(public,'contact',enquiry,token)[1]['reference']==asked['reference'] and len(inbox)==2
assert len(notices)==3 and asked['reference'] in parts(notices[2])[0] and 'Private question' not in parts(notices[2])[0]

desk=client();_,b=call(desk,'bootstrap');code,login=call(desk,'login',dict(username='testdesk',password='Altus-local-test-only!'),b['csrf']);assert code==200,(code,login)
staff=login['csrf'];code,made=call(desk,'admin-create',body(free[2],mode='online'),staff) if boot['online_available'] else call(desk,'admin-create',body(free[2]),staff)
assert code==201 and made['emailed'] is True,(code,made)
if boot['online_available']:assert '₹1,500' in parts(inbox[2])[0] and 'Shaikpet' not in parts(inbox[2])[0]
desk_list=call(desk,'admin-list',{'from':date,'to':date,'doctor':'','status':'','search':tag,'page':1},staff)[1];rows=desk_list['appointments']
office=call(desk,'admin-data&date='+date)[1];stored=next(e for e in office['enquiries'] if e['reference']==asked['reference'])['email']
if stored is None:assert [r['email'] for r in rows]==[None]*3,rows;print('Database not updated yet: emails are sent, addresses are not saved.')
else:assert [r['email'] for r in rows]==[to,None,to] and stored==to,(rows,stored)

# Reception marks the payment: confirmed once, with one email.
if desk_list['payments_ready']:
 paid=next(r for r in rows if r['reference']==saved['reference']);n=len(inbox)
 code,done=call(desk,'admin-payment',dict(id=paid['id']),staff);assert code==200 and done['emailed'] is (paid['email'] is not None),(code,done)
 if done['emailed']:
  for text in parts(inbox.pop()):
   for wanted in ['payment','confirmed','₹1,000','old reports','be on time',saved['reference']]:assert wanted in text,(wanted,text)
 assert call(desk,'admin-payment',dict(id=paid['id']),staff)[0]==409 and len(inbox)==n
 now=call(desk,'admin-list',{'from':date,'to':date,'doctor':'','status':'','search':saved['reference'],'page':1},staff)[1]['appointments'][0];assert now['status']=='confirmed' and now['payment_received_at'],now
 assert call(public,'admin-payment',dict(id=paid['id']),token)[0]==401
# An in-clinic follow-up may be free, so it is not asked to pay.
# Six emails a day for one address, then the booking is still saved without one.
sent=[call(desk,'admin-create',body(m,visit='Follow-up'),staff)[1] for m in free[3:7]];assert not any(s['payment_requested'] for s in sent) and not qr(inbox[-1]) and 'UPI' not in parts(inbox[-1])[0];sent=[s['emailed'] for s in sent];assert sent==[True]*3+[False] and len(inbox)==6,(sent,len(inbox))
assert len(notices)==3,'desk bookings do not notify the clinic'
# The mail server is down: the enquiry is saved and the page does not claim an email.
server.shutdown();server.server_close()
code,down=call(public,'contact',{**enquiry,'email':'down@patient.test','request_key':str(uuid.uuid4())},token);assert code==201 and down['emailed'] is False and down['reference'],(code,down)
print('PASS: booking, enquiry and desk emails, clinic notices, no repeats, no private details, validation, daily limit, and saved requests when mail is down.')
