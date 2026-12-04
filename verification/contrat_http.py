"""Vérification du contrat HTTP sur les seules API locales du laboratoire.

Exiger API_KEY dans l'environnement. Ne jamais utiliser une base de production.
Le rapport conserve uniquement les statuts et noms des contrôles, sans secret.
"""
import json
import os
import time
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path


def verifier_api(nom, port, cle):
    controles = []
    produit_id = None
    titre = "Contrat HTTP " + uuid.uuid4().hex[:12]
    erreur_validation = 422 if nom == "laravel" else 400

    def appeler(methode, chemin, corps=None, authentification="valide"):
        entetes = {"Accept": "application/json", "Content-Type": "application/json"}
        if authentification != "absente":
            entetes["Authorization"] = "Bearer " + (cle if authentification == "valide" else "cle-invalide-de-test")
        requete = urllib.request.Request(
            f"http://127.0.0.1:{port}{chemin}",
            data=None if corps is None else json.dumps(corps).encode(),
            headers=entetes, method=methode,
        )
        try:
            reponse = urllib.request.urlopen(requete, timeout=20)
        except urllib.error.HTTPError as erreur:
            reponse = erreur
        with reponse:
            brut = reponse.read()
            return reponse.code, json.loads(brut) if brut else None, brut

    def controle(libelle, methode, chemin, attendu, corps=None, auth="valide", condition=None):
        debut = time.monotonic()
        ligne = {"api": nom, "controle": libelle, "methode": methode, "chemin": chemin, "attendu": attendu}
        try:
            statut, donnees, brut = appeler(methode, chemin, corps, auth)
            ligne["statut"] = statut
            if statut != attendu:
                raise AssertionError(f"Statut {statut}, attendu {attendu}")
            if condition is not None and not condition(donnees, brut):
                raise AssertionError("Le contenu de la réponse ne respecte pas le contrat")
            ligne["reussi"] = True
            return donnees
        except Exception as erreur:
            # Ni réponse brute ni en-têtes dans les messages d'échec.
            ligne["reussi"] = False
            ligne["erreur"] = str(erreur) if isinstance(erreur, AssertionError) else type(erreur).__name__
            return None
        finally:
            ligne["secondes"] = round(time.monotonic() - debut, 4)
            controles.append(ligne)

    def prix(donnees, attendu):
        return isinstance(donnees, dict) and Decimal(str(donnees.get("price"))) == Decimal(attendu)

    try:
        controle("Santé et connexion SQL", "GET", "/api/health", 200)
        controle("Lecture sans clé refusée", "GET", "/api/products", 401, auth="absente")
        controle("Écriture avec mauvaise clé refusée", "POST", "/api/products", 401,
                 {"name": titre, "price": 1}, auth="invalide")
        invalides = [
            ("Nom vide refusé", {"name": "", "price": 1}),
            ("Prix négatif refusé", {"name": titre, "price": -1}),
            ("Trois décimales refusées", {"name": titre, "price": 1.234}),
            ("Dépassement du montant refusé", {"name": titre, "price": 100000000}),
            ("Nom trop long refusé", {"name": "x" * 256, "price": 1}),
        ]
        for libelle, corps in invalides:
            controle(libelle, "POST", "/api/products", erreur_validation, corps)
        creation = controle("Création au prix zéro", "POST", "/api/products", 201,
                            {"name": titre, "price": 0},
                            condition=lambda d, _: prix(d, "0") and d.get("name") == titre and isinstance(d.get("id"), int) and d["id"] > 0)
        if not creation:
            return controles
        produit_id = creation["id"]
        chemin = f"/api/products/{produit_id}"
        controle("Lecture du produit créé", "GET", chemin, 200,
                 condition=lambda d, _: d.get("name") == titre and prix(d, "0"))
        controle("PATCH conserve le nom", "PATCH", chemin + "/price", 200, {"price": 19.95},
                 condition=lambda d, _: d.get("name") == titre and prix(d, "19.95"))
        titre_modifie = titre + " modifié"
        controle("PUT modifie nom et prix", "PUT", chemin, 200, {"name": titre_modifie, "price": 129.99},
                 condition=lambda d, _: d.get("name") == titre_modifie and prix(d, "129.99"))
        controle("Liste ordonnée contenant le produit", "GET", "/api/products", 200,
                 condition=lambda d, _: isinstance(d, list) and any(p.get("id") == produit_id for p in d)
                 and [p["id"] for p in d] == sorted(p["id"] for p in d))
        controle("Modification relue en base", "GET", chemin, 200,
                 condition=lambda d, _: d.get("name") == titre_modifie and prix(d, "129.99"))
        controle("Suppression sans corps", "DELETE", chemin, 204,
                               condition=lambda _, brut: brut == b"")
        controle("Lecture après suppression", "GET", chemin, 404)
        controle("PUT ne recrée pas un produit supprimé", "PUT", chemin, 404, {"name": titre, "price": 1})
        controle("Seconde suppression renvoie 404", "DELETE", chemin, 404)
    finally:
        if produit_id is not None:
            # Nettoyage limité à l'identifiant créé par cette exécution.
            try:
                appeler("DELETE", f"/api/products/{produit_id}")
            except Exception:
                pass
    return controles


def main():
    cle = os.environ.get("API_KEY")
    if not cle:
        raise SystemExit("API_KEY doit être définie localement, sans être affichée")
    lignes = []
    for nom, port in [("spring", 8080), ("express", int(os.environ.get("EXPRESS_PORT", "3000"))), ("laravel", 8000)]:
        lignes.extend(verifier_api(nom, port, cle))
    dossier = Path("results/contracts")
    dossier.mkdir(parents=True, exist_ok=True)
    echecs = sum(not ligne["reussi"] for ligne in lignes)
    (dossier / "resultats.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=2), encoding="utf-8")
    suite = ET.Element("testsuite", name="Contrat HTTP réel des trois API", tests=str(len(lignes)), failures=str(echecs))
    for ligne in lignes:
        cas = ET.SubElement(suite, "testcase", classname=ligne["api"], name=ligne["controle"], time=str(ligne["secondes"]))
        if not ligne["reussi"]:
            ET.SubElement(cas, "failure", message=ligne["erreur"])
    ET.ElementTree(suite).write(dossier / "contrat-http.xml", encoding="utf-8", xml_declaration=True)
    print(f"Contrat HTTP : {len(lignes)} contrôles exécutés, {echecs} échec(s).")
    raise SystemExit(1 if echecs or len(lignes) != 54 else 0)


if __name__ == "__main__":
    main()
