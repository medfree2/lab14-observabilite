from pathlib import Path
import secrets,base64
p=Path('.env')
if p.exists():
    raise SystemExit('.env existe déjà : il est conservé.')
p.write_text('MYSQL_ROOT_PASSWORD='+secrets.token_urlsafe(24)+'\nDB_PASSWORD='+secrets.token_urlsafe(24)+'\nAPI_KEY='+secrets.token_urlsafe(32)+'\nAPP_KEY=base64:'+base64.b64encode(secrets.token_bytes(32)).decode()+'\n')
p.write_text(p.read_text()+'GRAFANA_PASSWORD='+secrets.token_urlsafe(24)+'\n')
p.chmod(0o600)
print('Configuration locale créée ; les secrets ne sont pas affichés.')
