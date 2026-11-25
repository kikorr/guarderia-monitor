"""2FA TOTP del login (25-nov-2026). Sin red: sesión simulada; secreto = vector RFC 6238
(ASCII '12345678901234567890'), nunca el real."""
import os, sys, logging, io
os.environ.update(FICHAJE_URL="", FICHAJE_DNI="", FICHAJE_HILO="0", TG_BOT_TOKEN="x", TG_CHAT_ID="1",
                  WL_USER="usuario-inventado", WL_PASS="clave-inventada", GUARDERIA_TOTP="1",
                  GUARDERIA_TOTP_SECRET="GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", WL_COOKIES_FILE="/tmp/tt/cookies.json")
os.makedirs("/tmp/tt", exist_ok=True)
sys.path.insert(0, "/app")
buf = io.StringIO()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", handlers=[logging.StreamHandler(buf)])
import monitor as M
def res(n, ok): print(("PASS " if ok else "FAIL ") + n)

# 1) vectores RFC 6238 (SHA1, últimos 6 dígitos)
S = M.TOTP_SECRET
res("rfc6238 t=59", M.totp_code(S, 59) == "287082")
res("rfc6238 t=1111111109", M.totp_code(S, 1111111109) == "081804")
res("rfc6238 t=2000000000", M.totp_code(S, 2000000000) == "279037")

LOGIN = '<form id="fLogin" action="/index.php"><input name="_token" value="tok"></form>'
VERIF = ('<form method="post" action="/DobleFactor/verificar.php"><input type="hidden" name="_df" value="df1">'
         '<input type="hidden" name="modo" value="app"><input name="codigo"></form><a href="/logout.php">x</a>')
DENTRO = '<a href="/logout.php">salir</a><a href="aulas/aula.php?sid=1">aula</a>'
class R:
    def __init__(self, text, url): self.text, self.url, self.status_code, self.history = text, url, 200, []
    def raise_for_status(self): pass
class Ses:
    def __init__(self, rechazos=0):
        self.rechazos, self.posts = rechazos, []
        import requests; self.cookies = requests.cookies.RequestsCookieJar()
    def get(self, url, timeout=0): return R(LOGIN, "https://comunidaddefamilias.com/")
    def post(self, url, data=None, timeout=0):
        self.posts.append((url, dict(data)))
        if url.endswith("/index.php"): return R(VERIF, "https://comunidaddefamilias.com/DobleFactor/verificar.php")
        if self.rechazos: self.rechazos -= 1; return R(VERIF, "https://comunidaddefamilias.com/DobleFactor/verificar.php")
        return R(DENTRO, "https://centro.workandlife.com/index.php")
M.time.sleep = lambda s: M.time.__dict__  # sin esperas reales
avisos = []; M.alert_once = lambda k, *a, **kw: avisos.append(k)

ses = Ses(); M.requests.Session = lambda: ses; M._totp_last_counter = 0
s = M.do_login()
v = [d for u, d in ses.posts if "verificar" in u]
res("login con 2FA devuelve sesión", s is ses)
res("envía _df, modo y codigo de 6 dígitos", len(v) == 1 and v[0]["_df"] == "df1" and v[0]["modo"] == "app" and len(v[0]["codigo"]) == 6)
res("origen del centro tras 2FA", M.PORTAL_ORIGIN == "https://centro.workandlife.com")
res("cookies guardadas 0600", os.path.exists("/tmp/tt/cookies.json") and (os.stat("/tmp/tt/cookies.json").st_mode & 0o777) == 0o600)

ses = Ses(rechazos=1); M._totp_last_counter = 0; avisos.clear()
s = M.do_login()
res("reintento tras rechazo", s is ses and len([1 for u, _ in ses.posts if "verificar" in u]) == 2)
ses = Ses(rechazos=5); M._totp_last_counter = 0; avisos.clear()
res("3 rechazos -> None + aviso", M.do_login() is None and "login-2fa-fail" in avisos)

M.TOTP_ENABLED = False; ses = Ses(); avisos.clear()
res("flag a 0 -> None + aviso", M.do_login() is None and "login-2fa-off" in avisos)
M.TOTP_ENABLED = True

res("pantalla 2FA NO cuenta como dentro", not M._looks_logged_in(R(VERIF, "https://comunidaddefamilias.com/DobleFactor/verificar.php")))
res("dentro de verdad sí", M._looks_logged_in(R(DENTRO, "https://centro.workandlife.com/index.php")))
log = buf.getvalue()
res("log sin secreto", S not in log)
res("log sin códigos", not any(d.get("codigo", "~") in log for _, d in ses.posts))
