(() => {
  const form = document.querySelector('#bookingForm');
  const contact = document.querySelector('#contactForm');
  if (!form && !contact) return;
  let csrf;
  async function api(action, body) {
    let response;
    try { response = await fetch('api/index.php?action=' + action, {credentials:'same-origin', cache:'no-store', ...(body ? {method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(body)} : {})}); }
    catch { throw Error('Unable to connect. Please retry or call 99668 81811.'); }
    let data;
    try { data = await response.json(); } catch { throw Error('Online booking is being connected. Please call 99668 81811.'); }
    if (!response.ok) throw Error(data.error || 'Please try again.');
    return data;
  }
  function status(parent) { const p=document.createElement('p'); p.setAttribute('role','status'); p.className='form-note full'; parent.append(p); return p; }
  async function bootstrap(){const data=await api('bootstrap');csrf=data.csrf;return data;}
  let boot = bootstrap();
  // Handle unavailable hosting without an unhandled rejection before submit.
  boot.catch(() => {});
  function keyFor() { let previous='', key=''; return body => {const next=JSON.stringify(body); if(next!==previous){previous=next;key=crypto.randomUUID();} return key;}; }
  if (contact) {
    const note=status(contact);let key=keyFor(),sending=false;
    contact.addEventListener('submit',async event => {
      event.preventDefault(); if(sending||!contact.reportValidity()) return;
      const button=contact.querySelector('[type=submit]');sending=true;button.disabled=true;note.textContent='Sending your enquiry…';
      try {await bootstrap(); const body=Object.fromEntries(new FormData(contact)); body.request_key=key(body); const result=await api('contact',body); note.textContent='Thank you. Your enquiry has been saved. Reference: '+result.reference+'. Our front desk will get in touch.'+(result.emailed?' We have emailed a confirmation to '+body.email+'.':''); contact.reset();key=keyFor();}
      catch(error){note.textContent=error.message;} finally{sending=false;button.disabled=false;}
    });
  }
  if(!form) return;
  const calendar=document.querySelector('#bookingCalendar'), note=document.querySelector('#bookingSlotStatus');
  const dateInput=form.elements.date, doctor=form.elements.doctor, timeInput=form.elements.slot, submit=form.querySelector('[type=submit]');
  const slug=()=>doctor.selectedIndex===1?'mounika':'chetan';
  const doctorDetails={
    chetan:{name:'Dr. Chetan Veeramaneni',specialty:'Nephrologist & Renal Transplant Physician',registration:'93478',photo:'assets/img/dr-chetan-profile-960-fd3035f6a8.webp'},
    mounika:{name:'Dr. T. Mounika Rao',specialty:'ENT, Head & Neck Surgeon',registration:'89681',photo:'assets/img/dr-mounika-960-5029c4c306.webp'}
  };
  const modeDetails={
    clinic:{label:'In-clinic visit',fee:'₹1,000',feeLabel:'Consultation fee',place:'Shaikpet, Hyderabad',note:'One free follow-up visit within 10 days.'},
    online:{label:'Online consultation',fee:'₹1,500',feeLabel:'Online consultation fee',place:'Online consultation',note:'We will email you a payment QR code. Our front desk will share the joining details.'}
  };
  const mode=()=>form.elements.mode.value==='online'?'online':'clinic';
  function updateMode(){
    const detail=modeDetails[mode()];
    document.querySelector('#bookingFee').textContent=detail.fee;
    document.querySelector('#bookingFeeLabel').textContent=detail.feeLabel;
    document.querySelector('#bookingPlace').textContent=detail.place;
    document.querySelector('#bookingModeNote').textContent=detail.note;
  }
  // The server reports whether its database can store online consultations yet.
  function applySetup(setup){
    const available=setup.online_available===true;
    document.querySelector('#bookingMode').hidden=!available;
    if(!available)form.querySelector('#mode-clinic').checked=true;
  }
  function updateDoctor(){
    const detail=doctorDetails[slug()];
    document.querySelector('#bookingDoctorName').textContent=detail.name;
    document.querySelector('#bookingDoctorSpecialty').textContent=detail.specialty;
    document.querySelector('#bookingDoctorRegistration').textContent='NMR registration no. '+detail.registration;
    const photo=document.querySelector('#bookingDoctorPhoto');photo.removeAttribute('srcset');photo.removeAttribute('sizes');photo.src=detail.photo;photo.alt=detail.name;
  }
  let key=keyFor(); let today='',max='',selected='',visible,slots=[],minute=null,sequence=0,loading=true,ready=false;
  const dateKey=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
  function render() {
    updateDoctor();updateMode();
    const selectedSlot=slots.find(s=>s.minute===minute);
    document.querySelector('#bookingSelection').textContent=selectedSlot?'Selected: '+selected+' at '+selectedSlot.label+' · '+doctorDetails[slug()].name+' · '+modeDetails[mode()].label+' ('+modeDetails[mode()].fee+')':'Choose a date and time for your visit.';
    calendar.innerHTML='<strong class="booking-time-label">Preferred time · India time</strong><div class="booking-times"></div>';
    dateInput.min=today;dateInput.max=max;
    const times=calendar.querySelector('.booking-times');
    slots.forEach(slot=>{const b=document.createElement('button');b.type='button';b.textContent=slot.label;b.dataset.time=slot.minute;b.setAttribute('aria-pressed',String(slot.minute===minute));b.disabled=loading||!ready;times.append(b);});
    if(!slots.length) times.textContent=loading?'Checking availability…':'No available times. Please choose another date.';
    dateInput.value=selected; submit.disabled=loading||!ready||minute===null;
  }
  async function load() {
    const seq=++sequence; loading=true; slots=[]; minute=null; render(); note.textContent='';
    try { if(!ready){const setup=await api('bootstrap');if(seq!==sequence)return;csrf=setup.csrf;today=setup.today;max=setup.max_date;applySetup(setup);ready=true;if(selected<today)selected=today;} const data=await api('availability&doctor='+encodeURIComponent(slug())+'&date='+selected); if(seq!==sequence)return; today=data.today; slots=data.slots; }
    catch(error){if(seq!==sequence)return;ready=false;slots=previewTimes();note.textContent=error.message;}
    loading=false;render();
  }
  dateInput.addEventListener('change',()=>{
    if(!dateInput.value||!dateInput.checkValidity())return;
    selected=dateInput.value;load();
  });
  calendar.addEventListener('click',event=>{
    const button=event.target.closest('[data-time]');if(!button||button.disabled)return;
    minute=Number(button.dataset.time);timeInput.value=slots.find(s=>s.minute===minute).label;
    render();calendar.querySelector('[data-time="'+minute+'"]').focus();
  });
  form.querySelectorAll('[name=specialty]').forEach(r=>r.addEventListener('change',()=>{doctor.selectedIndex=r.id==='spec-ent'?1:0;if(today)load();}));
  form.querySelectorAll('[name=mode]').forEach(r=>r.addEventListener('change',render));
  doctor.addEventListener('change',()=>{document.querySelector(slug()==='mounika'?'#spec-ent':'#spec-kidney').checked=true;if(today)load();});
  if(new URLSearchParams(location.search).get('s')==='ent'){doctor.selectedIndex=1;document.querySelector('#spec-ent').checked=true;}
  function previewTimes() {
    return Array.from({length:8},(_,i)=>({minute:1080+i*30,label:(6+Math.floor(i/2))+':'+(i%2?'30':'00')+' PM'}));
  }
  // Present the picker immediately, even while the booking service is offline.
  const indiaDate=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'});
  const parts=Object.fromEntries(indiaDate.formatToParts(new Date()).map(p=>[p.type,p.value]));
  today=parts.year+'-'+parts.month+'-'+parts.day;selected=today;
  visible=new Date(today+'T12:00:00');visible.setDate(1);
  const limit=new Date(today+'T12:00:00');limit.setDate(limit.getDate()+90);max=dateKey(limit);
  dateInput.required=true;document.querySelector('#bookingDateFallback').hidden=false;
  document.querySelector('#bookingTimeFallback').hidden=true;calendar.hidden=false;slots=previewTimes();render();
  boot.then(data=>{
    ready=true;today=data.today;max=data.max_date;applySetup(data);selected=today;visible=new Date(today+'T12:00:00');visible.setDate(1);load();
  }).catch(error=>{loading=false;ready=false;slots=previewTimes();render();note.textContent=error.message;});
  const successDialog=document.querySelector('#bookingSuccessDialog');
  successDialog.querySelector('button').addEventListener('click',()=>successDialog.close());
  successDialog.addEventListener('click',event=>{if(event.target===successDialog)successDialog.close();});
  function showSuccess(booking){
    document.querySelector('#bookingSuccessDoctor').textContent=booking.doctor;
    document.querySelector('#bookingSuccessMode').textContent=booking.mode;
    document.querySelector('#bookingSuccessTime').textContent=booking.time;
    document.querySelector('#bookingSuccessReference').textContent=booking.reference;
    const sent=booking.emailed?(booking.payment?'To confirm your appointment, please pay using the QR code we have emailed to ':'We have emailed these details to ')+booking.emailed+'. If you do not see the email, check your spam folder.':'';
    document.querySelector('#bookingSuccessText').textContent=booking.payment?'Thank you. Your appointment has been booked on our website.':'Thank you. We have received your appointment request, and our front desk will confirm it with you.';
    const emailNote=document.querySelector('#bookingSuccessEmail');emailNote.textContent=sent;emailNote.hidden=!sent;
    if(successDialog.showModal){successDialog.showModal();return;}
    // Browsers without dialog support keep the message inside the form.
    const success=document.querySelector('#formSuccess');
    success.textContent='Booking successful. '+booking.doctor+', '+booking.mode+', '+booking.time+'. Reference: '+booking.reference+'.'+(booking.payment?'':' Our front desk will confirm it with you.')+(sent?' '+sent:'');success.classList.add('show');
  }
  function clearForm(){
    form.reset();timeInput.value='';key=keyFor();selected=today;
    if(new URLSearchParams(location.search).get('s')==='ent'){doctor.selectedIndex=1;document.querySelector('#spec-ent').checked=true;}
  }
  form.addEventListener('submit',async event=>{
    event.preventDefault();if(!form.reportValidity()||loading||minute===null)return;
    submit.disabled=true; document.querySelector('#formSuccess').classList.remove('show');
    const fields=new FormData(form),body={name:fields.get('name'),phone:fields.get('phone'),email:fields.get('email').trim(),age:fields.get('age')===''?null:Number(fields.get('age')),doctor:slug(),mode:mode(),date:selected,minute,visit:fields.get('visit'),message:fields.get('message'),website:fields.get('website')};body.request_key=key(body);
    const booking={doctor:doctorDetails[slug()].name,mode:modeDetails[mode()].label+' · '+modeDetails[mode()].fee,time:new Date(selected+'T12:00:00').toLocaleDateString('en-IN',{weekday:'long',day:'numeric',month:'long',year:'numeric'})+' at '+slots.find(s=>s.minute===minute).label};
    try {const result=await api('book',body);clearForm();showSuccess({...booking,reference:result.reference,emailed:result.emailed===true?body.email:'',payment:result.payment_requested===true});await load();}
    catch(error){await load();note.textContent=error.message;}finally{submit.disabled=loading||!ready||minute===null;}
  });
})();
