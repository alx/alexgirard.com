---
title: Diagnostiquer une erreur dans un assistant documentaire
description: Un test simple pour distinguer les erreurs de recherche et de génération.
---
Un assistant annonce un délai de retour de 30 jours. Les conditions actuelles indiquent 14 jours. Avant de changer de modèle, conservez la question, les passages retrouvés et les versions des documents.

### Rejouer la question avec le bon passage

Reprenez la même consigne avec le seul paragraphe indiquant les 14 jours. Si la réponse s’améliore, vérifiez si la recherche a retenu une ancienne version, coupé la règle en deux ou privilégié une exception.

Si l’erreur persiste, demandez au modèle de citer la phrase qui justifie sa réponse. Comparez la citation au texte fourni. Une explication convaincante peut masquer une condition oubliée.

### Tester l’absence de réponse

Retirez les conditions de retour. L’assistant devrait signaler le manque d’information. Conservez ces trois cas pour tester chaque changement d’index ou de modèle dans un [système auto-hébergé](/fr/work/colette/).
