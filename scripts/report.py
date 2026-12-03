import json,csv,statistics,html
from pathlib import Path
rows=[]
for f in Path('results').rglob('summary.json'):
 if 'benchmarks' in str(f):rows.extend(json.loads(f.read_text()))
assert rows,'Aucun résultat réel trouvé : exécuter les scénarios JMeter.'
rows.sort(key=lambda r:(r['users'],r['scenario'],r['framework'],r['repetition']))
out=Path('results/rapport');out.mkdir(parents=True,exist_ok=True)
with (out/'comparaison.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
lines=['# Rapport comparatif — mesures réelles','', 'Les valeurs proviennent exclusivement des fichiers JTL et des métriques Docker.','', '| API | Utilisateurs | Scénario | Répétition | Profil | Moyenne ms | P95 ms | req/s | Erreurs % | CPU moyen % | Mémoire max MiB |','|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|']
for r in rows:
 cells=[r['framework'],r['users'],r['scenario'],r['repetition'],r['profile']]+[round(r[k],2) if r[k] is not None else 'non mesuré' for k in ['average_ms','p95_ms','throughput_req_s','error_percent','cpu_mean_percent','memory_max_mib']];lines.append('| '+' | '.join(map(str,cells))+' |')
lines+=['','## Analyse et limites','','Comparer à scénario et charge identiques. Le débit CRUD compte les requêtes HTTP, pas les transactions métier complètes. Les écritures créent puis modifient et suppriment des identifiants propres à chaque thread ; les lignes initiales ne sont pas supprimées. La base est remise à zéro avant chaque mesure.','','Les limites Docker sont identiques en mémoire totale ; Laravel inclut FPM et nginx, avec 0.1 CPU supplémentaire pour nginx. La JVM est préchauffée par 30 requêtes, ce qui ne garantit pas la stabilisation du JIT. CPU et mémoire sont échantillonnés : ils ne représentent pas des pics continus. Les runners GitHub partagent des ressources et peuvent varier entre jobs. Les profils courts servent à vérifier le protocole, sans conclure sur une hiérarchie de performance.','','Pour une étude de capacité, utiliser les durées complètes 60/120/180/240 secondes, répéter au moins 3 fois sur la même machine, alterner l’ordre des frameworks et comparer les médianes. Aucune technologie ne domine systématiquement.']
(out/'RAPPORT.md').write_text('\n'.join(lines)+'\n')
body='<html lang="fr"><meta charset="utf-8"><title>Comparaison des backends</title><style>body{font:16px Arial;margin:40px;color:#172b44}table{border-collapse:collapse}td,th{padding:10px;border:1px solid #ddd}th{background:#e8eff8}</style><h1>Comparaison des backends — mesures réelles</h1><table><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in ['API','Utilisateurs','Scénario','Profil','Moyenne ms','P95 ms','req/s','Erreurs %'])+'</tr>'
for r in rows:body+='<tr>'+''.join('<td>'+html.escape(str(round(v,2) if isinstance(v,float) else v))+'</td>' for v in [r['framework'],r['users'],r['scenario'],r['profile'],r['average_ms'],r['p95_ms'],r['throughput_req_s'],r['error_percent']])+'</tr>'
body+='</table><p>Voir RAPPORT.md pour le protocole, les limites et l’analyse critique.</p></html>'; (out/'rapport.html').write_text(body)
print(f'{len(rows)} mesures réelles exportées dans {out}')
