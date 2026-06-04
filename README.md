# Eliza 
Le projet consiste à créer un chatbot intelligent inspiré de ELIZA, mais avec un objectif moderne : répondre à un vrai besoin d’entreprise

## Element utiliser pour ce projet
Nous avons également regroupé l'ensemble des bibliothèques nécessaires dans un fichier `requirements.txt`. Grâce à ce fichier, toutes les dépendances peuvent être installées en une seule fois avec la commande suivante :
>```pip install -r requirements.txt```

## Lancement
Le bot peut être lancé en mode Discord avec :

```python main.py --mode discord```


## Commandes utiles
Le bot comprend surtout des messages en langage naturel. La commande explicite principale est :

```!gym guide``` : affiche l’aide et les exemples

Exemples de requêtes reconnues :

!gym horaires yoga demain
!gym yoga lundi soir
!gym je veux reserver crossfit mardi 19h
!gym abonnement annuel
!gym coach musculation

Mots-clés utiles :

Salutation : bonjour, salut, hello, bonsoir
Aide : aide, help, commandes, guide
Cours : cours, yoga, crossfit, pilates, cardio, musculation, zumba
Horaires : horaire, horaires, quand, disponible, matin, midi, soir
Réservation : reserver, reservation, inscrire, seance
Abonnement : abonnement, forfait, prix, mensuel, trimestriel, annuel
Coach : coach, entraineur, prof
Annulation : annuler, supprimer, desinscrire

## Notes
Le bot accepte aussi certaines réponses courtes selon le contexte, comme : oui, non, yes, no.
