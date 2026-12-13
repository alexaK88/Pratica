"""Explicit navigation hints, not legal requirements or verified listings."""
from urllib.parse import urlencode

DIRECTORIES = {
    'post': ('Post offices / Sportello Amico', 'ufficio postale Sportello Amico', 'https://www.portaleimmigrazione.it/ITA/ricercastrutture.html', 'Check that the branch handles your specific postal application.'),
    'questura': ('Questura / immigration office', 'Questura ufficio immigrazione', 'https://questure.poliziadistato.it/', 'Check jurisdiction, office function and appointment instructions.'),
    'registry': ('Municipal registry', 'Comune ufficio anagrafe', 'https://www.anagrafenazionale.interno.it/', 'Check the municipality responsible for the procedure.'),
    'print': ('Printing and photocopies', 'copisteria stampa fotocopie', None, 'Ask about printing, scanning and document format before visiting.'),
    'photo': ('ID photographs', 'fototessere fotografo', None, 'Confirm the required format before purchase.'),
    'stamp': ('Revenue stamps', 'tabaccheria marche da bollo', None, 'Check whether a revenue stamp is required and its correct amount.'),
    'patronato': ('Patronato / administrative support', 'patronato assistenza immigrati', 'https://www.portaleimmigrazione.it/ITA/ricercastrutture.html', 'Confirm the procedure, languages and any charges directly.'),
    'lawyer': ('Immigration lawyers', 'avvocato diritto immigrazione', 'https://servizi.cassaforense.it/CFor/ElencoNazionaleAvvocati/elenconazionaleavvocati_pg.cfm', 'Verify bar registration, specialization, fees and availability independently.'),
    'community': ('Community and migrant support', 'sportello immigrati associazione', None, 'Check the organization’s services and eligibility.'),
    'university': ('University international office', 'università ufficio studenti internazionali', None, 'Use your own university’s official student services.'),
    'translation': ('Translation and interpretation', 'traduzioni interpreti traduzioni giurate', None, 'Check whether certification is required for your purpose.'),
}
RELEVANCE = {
    'hospitality': ['questura','print','patronato','lawyer','community'],
    'residence_permit_renewal': ['post','questura','print','photo','stamp','patronato','lawyer','university','translation'],
    'residence_change': ['registry','print','patronato','community','lawyer'],
}
PROVIDERS = [
    {'id':'demo-law','name':'Demo immigration lawyer','category':'Legal assistance','languages':['Italian','English'],'procedures':list(RELEVANCE),'description':'Simulated legal consultation; not a licensed provider.'},
    {'id':'demo-adviser','name':'Demo administrative adviser','category':'Administrative support','languages':['Italian','English'],'procedures':list(RELEVANCE),'description':'Simulated application preparation support.'},
    {'id':'demo-community','name':'Demo community desk','category':'Community support','languages':['Italian','English'],'procedures':list(RELEVANCE),'description':'Simulated community navigation support.'},
]

# Small, non-exhaustive starter directory. No claimed affiliation or real-time hours.
PAVIA = {
    'questura': [('Questura di Pavia (main headquarters)', 'Via Rismondo 68, 27100 Pavia, Italia', 'https://questure.poliziadistato.it/it/Pavia', 'Confirm the exact immigration desk and access arrangements.')],
    'registry': [('Ufficio Anagrafe — Comune di Pavia', 'Piazza Municipio 2, 27100 Pavia, Italia', 'https://www.comune.pavia.it/amministrazione/ufficio-anagrafe', 'Check current appointment instructions before visiting.')],
    'university': [('University of Pavia — residence permit helpdesk', 'Via Sant’Agostino 1, Pavia, Italia', 'https://gopa.unipv.it/site/uffici-area?nome=RESIDENCE+PERMIT+HELP-DESK+FOR+INTERNATIONAL+STUDENTS', 'University-listed temporary location; reconfirm before visiting.')],
    'patronato': [('INCA CGIL — Pavia', 'Via Damiano Chiesa 2, 27100 Pavia, Italia', 'https://www.inca.it/dove-siamo/sedi-in-italia.html', 'Confirm that the local office supports your specific application.')],
    'print': [('Copy Art', 'Piazza del Lino 12, Pavia, Italia', 'https://copyartpavia.it/', 'Business-listed address and printing services.'), ('LegoStampa', 'Via Defendente Sacchi 23, 27100 Pavia, Italia', 'https://www.legostampa.it/', 'Business-listed address and printing services.')],
    'post': [('Poste Italiane — Pavia Centro', 'Piazza della Posta 1, Pavia, Italia', 'https://laprovinciapavese.gelocal.it/pavia/cronaca/2025/02/24/news/ufficio_postale_chiuso_per_oltre_un_mese_con_il_progetto_polis-15019321/', 'Address reported in local press in February 2025; check current branch status and Sportello Amico eligibility via the official directory.')],
}

# Source-attributed local starter entries. Not a complete or distance-ranked directory.
TORINO = {
    'questura': [('Questura di Torino — ordinary permit appointments', 'Via Dorè 3, Torino, Italia', 'https://questure.poliziadistato.it/it/Torino/articolo/6886abcfd63e3074922804516', 'Ordinary permit applications with an appointment issued by Poste Italiane. Follow your notice.'), ('Questura di Torino — permit collection desk', 'Via Botticelli 116, Torino, Italia', 'https://questure.poliziadistato.it/it/Torino/articolo/6886abcfd63e3074922804516', 'Permit collection; not the ordinary application desk.')],
    'registry': [('Anagrafe Centrale', 'Via della Consolata 23, Torino, Italia', 'https://www.comune.torino.it/amministrazione/anagrafe-centrale-movimentazione-anagrafica', 'Check the applicable online or appointment route.')],
    'print': [('Copisteria Regina', 'Corso Regina Margherita 66/B, Torino, Italia', 'https://www.copisteriaregina.it/contatti/', 'Business-listed printing and copying services.'), ('La Eliografica', 'Via Passalacqua 4, Torino, Italia', 'https://www.laeliografica.com/', 'Business-listed printing and photocopying services.')],
    'community': [('Sportello InfoStranieri — Spazio Comune', 'Via Bologna 49/A, Torino, Italia', 'https://www.comune.torino.it/servizi/sportello-infostranieri', 'Municipal information and support; check access conditions.')],
    'patronato': [('Sportello InfoStranieri — municipal support', 'Via Bologna 49/A, Torino, Italia', 'https://www.comune.torino.it/servizi/sportello-infostranieri', 'Municipal information desk, not a patronato; ask for the relevant assistance route.')],
}

def maps_url(query: str, directions=False):
    return ('https://www.google.com/maps/dir/?' + urlencode({'api':1,'destination':query}) if directions else 'https://www.google.com/maps/search/?' + urlencode({'api':1,'query':query}))

def services(city: str, procedure: str):
    order = RELEVANCE.get(procedure, [])
    ids = order + [k for k in DIRECTORIES if k not in order]
    result = []
    for key in ids:
        title, query, official, note = DIRECTORIES[key]
        if city.casefold() in ('torino','turin') and key == 'questura':
            official = 'https://questure.poliziadistato.it/servizio/orari/5730dc9d7126f303742078'
        if city.casefold() in ('torino','turin') and key == 'registry':
            official = 'https://www.comune.torino.it/schede-informative/sedi-anagrafiche-orari'
        if city.casefold() == 'pavia' and key == 'questura':
            official = 'https://questure.poliziadistato.it/it/servizio/orari/5730dc9d223cf598846816'
        if city.casefold() == 'pavia' and key == 'registry':
            official = 'https://www.comune.pavia.it/amministrazione/ufficio-anagrafe'
        result.append({'id':key,'title':title,'suggested':key in order,'note':note,'search_url':maps_url(f'{query}, {city}, Italia'),'official_url':official,'local_listings':[{'name':name,'address':address,'source_url':source,'note':note,'directions_url':maps_url(address,True)} for name,address,source,note in (PAVIA.get(key,[]) if city.casefold()=='pavia' else TORINO.get(key,[]) if city.casefold() in ('torino','turin') and not (key=='questura' and procedure=='hospitality') else [])]})
    return result
