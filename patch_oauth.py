s = open('index.html', encoding='utf-8').read()

parser = """
if (location.hash.includes('access_token=')) {
  const p = new URLSearchParams(location.hash.substring(1));
  const at = p.get('access_token');
  if (at) {
    try {
      const pl = JSON.parse(atob(at.split('.')[1]));
      token = at;
      uid = pl.sub;
      uemail = pl.email || (pl.user_metadata && pl.user_metadata.user_name) || 'GitHub User';
      localStorage.setItem('zb_token', token);
      localStorage.setItem('zb_uid', uid);
      localStorage.setItem('zb_email', uemail);
      history.replaceState(null, '', location.pathname);
    } catch(e) {}
  }
}
"""

if 'access_token=' not in s:
    s = s.replace("let uemail = localStorage.getItem('zb_email') || '';", "let uemail = localStorage.getItem('zb_email') || '';" + parser)

btn = '<div class="oauth"><button onclick="oauth(\'github\')">GitHub</button></div>'
if "oauth('github')" not in s:
    s = s.replace('<div id="autherr"', btn + '<div id="autherr"')

open('index.html', 'w', encoding='utf-8').write(s)
print('PATCHED GITHUB OAUTH')
