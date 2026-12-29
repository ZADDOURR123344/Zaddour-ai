s = open('index.html', encoding='utf-8').read()

# إضافة زر Google قبل زر GitHub إن لم يكن موجوداً
if "oauth('google')" not in s:
    if "oauth('github')" in s:
        s = s.replace(
            "<button onclick=\"oauth('github')\">GitHub</button>",
            "<button onclick=\"oauth('google')\">Google</button><button onclick=\"oauth('github')\">GitHub</button>"
        )
    else:
        btn = '<div class="oauth"><button onclick="oauth(\'google\')">Google</button><button onclick="oauth(\'github\')">GitHub</button></div>'
        s = s.replace('<div id="autherr"', btn + '<div id="autherr"')

# إصلاح قراءة JWT (base64url + padding) ليعمل مع Google و GitHub
old_line = "const pl = JSON.parse(atob(at.split('.')[1]));"
new_line = "let b64 = at.split('.')[1].replace(/-/g,'+').replace(/_/g,'/'); while(b64.length%4) b64+='='; const pl = JSON.parse(atob(b64));"
s = s.replace(old_line, new_line)

open('index.html', 'w', encoding='utf-8').write(s)
print('GOOGLE BUTTON READY & JWT PARSER FIXED')
