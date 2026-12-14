# -*- coding: utf-8 -*-
import json, base64, time
from pathlib import Path
from datetime import datetime
from kivy.app import App
from kivy.lang import Builder
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.button import Button
from kivy.metrics import dp

KV = r'''
<RootUI>:
    orientation: "vertical"
    padding: "12dp"
    spacing: "8dp"
    canvas.before:
        Color:
            rgba: .035, .065, .12, 1
        Rectangle:
            pos: self.pos
            size: self.size
    Label:
        text: "[b]متن‌چین | مدیریت مجوز[/b]"
        markup: True
        font_size: "22sp"
        size_hint_y: None
        height: "48dp"
        color: .95, .82, .48, 1
    Label:
        id: key_status
        text: "وضعیت کلیدها"
        size_hint_y: None
        height: "30dp"
        color: .7, .85, 1, 1
    BoxLayout:
        size_hint_y: None
        height: "44dp"
        spacing: "6dp"
        Button:
            text: "کلید امضای مجوز"
            on_release: app.pick_key("sign")
        Button:
            text: "کلید رمزگشایی درخواست"
            on_release: app.pick_key("request")
    Label:
        text: "کد درخواست NREQ1"
        size_hint_y: None
        height: "26dp"
        color: 1,1,1,1
    TextInput:
        id: request_code
        hint_text: "NREQ1...."
        multiline: True
        size_hint_y: .25
        background_color: .08,.12,.2,1
        foreground_color: 1,1,1,1
    Button:
        text: "استخراج اطلاعات درخواست"
        size_hint_y: None
        height: "44dp"
        on_release: app.decode_request()
    GridLayout:
        cols: 2
        size_hint_y: None
        height: "100dp"
        spacing: "5dp"
        Label:
            text: "ایمیل"
            color: 1,1,1,1
        TextInput:
            id: email
            multiline: False
        Label:
            text: "نام دستگاه"
            color: 1,1,1,1
        TextInput:
            id: device
            multiline: False
        Label:
            text: "شناسه دستگاه"
            color: 1,1,1,1
        TextInput:
            id: machine
            multiline: False
    GridLayout:
        cols: 2
        size_hint_y: None
        height: "48dp"
        Label:
            text: "شناسه مجوز"
            color: 1,1,1,1
        TextInput:
            id: license_id
            multiline: False
            hint_text: "MATNCHIN-001"
    BoxLayout:
        size_hint_y: None
        height: "42dp"
        Label:
            text: "مدت اعتبار (روز)؛ صفر = دائمی"
            color: 1,1,1,1
            font_size: "12sp"
        TextInput:
            id: days
            text: "365"
            input_filter: "int"
            multiline: False
            size_hint_x: .35
    Button:
        text: "صدور و کپی کد فعال‌سازی"
        size_hint_y: None
        height: "48dp"
        background_color: .55,.39,.12,1
        on_release: app.issue()
    Label:
        text: "سوابق صدور"
        size_hint_y: None
        height: "26dp"
        color: .95,.82,.48,1
    TextInput:
        id: history
        readonly: True
        multiline: True
        background_color: .08,.12,.2,1
        foreground_color: .88,.92,1,1
    Button:
        text: "تازه‌سازی سوابق"
        size_hint_y: None
        height: "38dp"
        on_release: app.refresh_history()
'''
class RootUI(BoxLayout): pass

def b64u(b): return base64.urlsafe_b64encode(b).decode('ascii').rstrip('=')
def unb64u(s): return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))

class MatnchinManager(App):
    title = 'Matnchin License Manager'
    def build(self):
        self.data_dir = Path(self.user_data_dir); self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sign_path = self.data_dir / 'NazarAI_KeyGenerator_Private.pem'
        self.request_path = self.data_dir / 'NazarAI_Request_Private.pem'
        self.registry_path = self.data_dir / 'NazarAI_License_Registry.json'
        Builder.load_string(KV); self.root = RootUI(); self.refresh_keys(); self.refresh_history(); return self.root
    def msg(self, title, message):
        box=BoxLayout(orientation='vertical',padding=dp(12),spacing=dp(8)); box.add_widget(Label(text=message))
        b=Button(text='باشه',size_hint_y=None,height=dp(42)); box.add_widget(b)
        p=Popup(title=title,content=box,size_hint=(.9,.55)); b.bind(on_release=p.dismiss); p.open()
    def pick_key(self, which):
        chooser=FileChooserListView(path='/storage/emulated/0',filters=['*.pem'],dirselect=False)
        layout=BoxLayout(orientation='vertical',spacing=dp(6),padding=dp(8)); layout.add_widget(chooser)
        row=BoxLayout(size_hint_y=None,height=dp(44),spacing=dp(6)); ok=Button(text='انتخاب'); cancel=Button(text='انصراف')
        row.add_widget(ok); row.add_widget(cancel); layout.add_widget(row)
        pop=Popup(title='انتخاب فایل PEM',content=layout,size_hint=(.95,.9)); cancel.bind(on_release=pop.dismiss)
        def accept(*_):
            if not chooser.selection: self.msg('خطا','یک فایل PEM انتخاب کن.'); return
            try:
                raw=Path(chooser.selection[0]).read_bytes()
                from cryptography.hazmat.primitives import serialization
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
                from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
                key = serialization.load_pem_private_key(raw, password=None)
                if which == 'sign' and not isinstance(key, Ed25519PrivateKey):
                    raise ValueError('این فایل کلید امضای Ed25519 نیست.')
                if which == 'request' and not isinstance(key, RSAPrivateKey):
                    raise ValueError('این فایل کلید خصوصی RSA درخواست نیست.')
                (self.sign_path if which=='sign' else self.request_path).write_bytes(raw)
                self.refresh_keys(); pop.dismiss(); self.msg('انجام شد','کلید در فضای خصوصی برنامه ذخیره شد.')
            except Exception as e: self.msg('خطا',str(e))
        ok.bind(on_release=accept); pop.open()
    def refresh_keys(self):
        self.root.ids.key_status.text=('امضا: '+('آماده' if self.sign_path.exists() else 'وارد نشده')+' | درخواست: '+('آماده' if self.request_path.exists() else 'وارد نشده'))
    def decode_request(self):
        try:
            code=self.root.ids.request_code.text.strip()
            if not code.startswith('NREQ1.'): raise ValueError('قالب کد درخواست NREQ1 نیست.')
            if not self.request_path.exists(): raise RuntimeError('ابتدا NazarAI_Request_Private.pem را وارد کن.')
            from cryptography.hazmat.primitives import serialization, hashes
            from cryptography.hazmat.primitives.asymmetric import padding
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            parts=code.split('.')
            if len(parts)!=4: raise ValueError('ساختار درخواست ناقص است.')
            from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
            private=serialization.load_pem_private_key(self.request_path.read_bytes(),password=None)
            if not isinstance(private, RSAPrivateKey):
                raise ValueError('کلید واردشده برای رمزگشایی، کلید خصوصی RSA نیست.')
            wrapped,nonce,ciphertext=[unb64u(x) for x in parts[1:]]; aad=b'NazarAI-Request-v1'
            key=private.decrypt(wrapped,padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),algorithm=hashes.SHA256(),label=aad))
            data=json.loads(AESGCM(key).decrypt(nonce,ciphertext,aad).decode('utf-8'))
            self.root.ids.email.text=str(data.get('email','')); self.root.ids.machine.text=str(data.get('machine','')).upper()
            self.root.ids.device.text=str(data.get('device_name','Windows PC')); self.msg('موفق','اطلاعات درخواست استخراج شد.')
        except Exception as e: self.msg('خطا در خواندن درخواست',str(e))
    def load_registry(self):
        try:
            d=json.loads(self.registry_path.read_text(encoding='utf-8'))
            if isinstance(d.get('licenses'),dict): return d
        except Exception: pass
        return {'licenses':{}}
    def save_registry(self,d): self.registry_path.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    def issue(self):
        try:
            if not self.sign_path.exists(): raise RuntimeError('ابتدا NazarAI_KeyGenerator_Private.pem را وارد کن.')
            lid=self.root.ids.license_id.text.strip(); machine=self.root.ids.machine.text.strip().upper()
            email=self.root.ids.email.text.strip().lower(); device=self.root.ids.device.text.strip(); days=int(self.root.ids.days.text or '0')
            if not lid or not machine: raise ValueError('شناسه مجوز و شناسه دستگاه الزامی است.')
            if days<0: raise ValueError('مدت اعتبار نامعتبر است.')
            reg=self.load_registry(); entry=reg['licenses'].setdefault(lid,{'devices':[],'issued':[],'email':email})
            devices=entry.setdefault('devices',[])
            if machine not in devices and len(devices)>=2: raise ValueError('این مجوز قبلاً روی دو دستگاه ثبت شده است.')
            if machine not in devices: devices.append(machine)
            now=int(time.time()); expires=0 if days==0 else now+days*86400
            payload={'license_id':lid,'machine':machine,'issued':now,'expires':expires,'type':'permanent' if days==0 else 'term'}
            raw=json.dumps(payload,sort_keys=True,separators=(',',':')).encode('utf-8')
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            private=serialization.load_pem_private_key(self.sign_path.read_bytes(),password=None)
            if not isinstance(private, Ed25519PrivateKey):
                raise ValueError('کلید امضا باید از نوع Ed25519 باشد.')
            token=b64u(raw)+'.'+b64u(private.sign(raw))
            entry.setdefault('issued',[]).append({'email':email,'device_name':device[:80],'machine':machine,'issued':now,'expires':expires,'days':days,'token':token})
            self.save_registry(reg)
            from kivy.core.clipboard import Clipboard
            Clipboard.copy(token); self.refresh_history(); self.msg('مجوز صادر شد','کد فعال‌سازی ساخته و کپی شد:\n\n'+token)
        except Exception as e: self.msg('خطا در صدور',str(e))
    def refresh_history(self):
        if not hasattr(self,'root'): return
        lines=[]
        for lid,entry in self.load_registry().get('licenses',{}).items():
            for item in reversed(entry.get('issued',[])):
                exp=item.get('expires',0); exp_text='دائمی' if not exp else datetime.fromtimestamp(exp).strftime('%Y-%m-%d')
                lines.append(f"{lid} | {item.get('device_name','')} | {exp_text}")
        self.root.ids.history.text='\n'.join(lines) if lines else 'هنوز مجوزی صادر نشده است.'

if __name__ == '__main__': MatnchinManager().run()
