"""The fixed cases: 100 messages to a help desk, each with the answer you want.

The program reads a message and fills in two fields: which queue handles it, and the
order number the customer mentions, or ``null`` when there is none. The messages were
written for this lesson, they are not real customer data.

Every case belongs to one kind of message. The kinds are what makes a regression
visible: an average over 100 cases can rise while one of the four kinds falls.

    order     the customer gives an order number (always five digits)
    none      there is no number at all
    other     there is a number, but it is a phone, a price, a date or an error code
    spanish   the message is in Spanish, 9 with an order number and 11 without
"""

from __future__ import annotations

from dataclasses import dataclass

QUEUES = ("billing", "shipping", "technical", "account")
KINDS = ("order", "none", "other", "spanish")


@dataclass(frozen=True)
class Case:
    text: str
    queue: str
    order: str | None
    kind: str


def _cases(kind: str, queue: str, *rows: tuple[str, str | None]) -> tuple[Case, ...]:
    return tuple(Case(text, queue, order, kind) for text, order in rows)


CASES: tuple[Case, ...] = (
    # --- order: the customer gives an order number
    *_cases(
        "order",
        "billing",
        ("I was charged twice for order 48213.", "48213"),
        ("Please send me an invoice for order 51077 with my company name on it.", "51077"),
        ("Order 39951 was refunded, but 20 dollars are missing.", "39951"),
        ("The discount code did not apply to order 60412.", "60412"),
        ("Why did I pay a service fee on order 27780?", "27780"),
        ("I canceled order 33190 and you still took the payment.", "33190"),
        ("The receipt for #71846 shows the wrong amount.", "71846"),
        ("How long until the refund for 45502 reaches my card?", "45502"),
    ),
    *_cases(
        "order",
        "shipping",
        ("Where is order 58231? It was due on Monday.", "58231"),
        ("Order 64019 arrived with a broken mug.", "64019"),
        ("The tracking for 29473 has not moved in days.", "29473"),
        ("Can you deliver order 80155 to my office instead?", "80155"),
        ("My order #36628 says delivered but nothing is here.", "36628"),
        ("One of the items in order 47390 was missing from the box.", "47390"),
        ("I received someone else's parcel instead of order 52964.", "52964"),
        ("Will 68807 get here before the weekend?", "68807"),
    ),
    *_cases(
        "order",
        "technical",
        ("The app crashes when I open order 73325.", "73325"),
        ("The page for order 20984 shows an error.", "20984"),
        ("The lamp from order 55710 does not turn on.", "55710"),
        ("I click on #41263 and the screen stays white.", "41263"),
        ("The headphones in order 66048 only play sound on one side.", "66048"),
        ("The button to print the label for 38517 does nothing.", "38517"),
        ("The kettle I bought in order 79432 stopped heating.", "79432"),
    ),
    *_cases(
        "order",
        "account",
        ("Order 24596 is on my profile, but I never bought anything. Was I hacked?", "24596"),
        ("I placed order 61138 as a guest. How do I add it to my profile?", "61138"),
        ("Please remove order 57209 from my purchase history.", "57209"),
        ("I changed my email after order 43871 and now I cannot sign in.", "43871"),
        ("My name is misspelled on my profile since order 35064.", "35064"),
        ("Move order 70293 from my old profile to the new one.", "70293"),
        ("I forgot the password I created with order 49650.", "49650"),
    ),
    # --- none: no number anywhere
    *_cases(
        "none",
        "billing",
        ("I was charged twice for the same thing.", None),
        ("Can I get an invoice with my company name on it?", None),
        ("You refunded me less than I paid.", None),
        ("Can I pay by bank transfer?", None),
        ("There is a fee on my statement that I do not recognize.", None),
        ("My discount code was accepted but the total did not change.", None),
        ("How long does a refund take to reach my card?", None),
        ("The price went up when I got to the checkout.", None),
    ),
    *_cases(
        "none",
        "shipping",
        ("My parcel was due on Monday and it is not here.", None),
        ("The box arrived crushed and a mug is broken.", None),
        ("Do you deliver to Norway?", None),
        ("The courier says it was delivered but I have nothing.", None),
        ("I got someone else's package by mistake.", None),
        ("Where do I find my tracking number?", None),
        ("One of the items was not in the box.", None),
        ("Can you leave the parcel with my neighbor?", None),
    ),
    *_cases(
        "none",
        "technical",
        ("The app closes every time I open my cart.", None),
        ("Product photos will not load on my phone.", None),
        ("The search bar finds nothing, whatever I type.", None),
        ("The lamp I bought will not turn on.", None),
        ("The page keeps reloading in a loop.", None),
        ("The size filter does not work.", None),
        ("I cannot upload a photo with my review.", None),
    ),
    *_cases(
        "none",
        "account",
        ("I forgot my password and the reset email never arrives.", None),
        ("How do I change the email address I sign in with?", None),
        ("Please delete my account and all my personal data.", None),
        ("Someone signed in to my profile from another country.", None),
        ("Can I merge my two profiles into one?", None),
        ("How do I turn on two-step verification?", None),
        ("I am locked out after too many attempts to sign in.", None),
    ),
    # --- other: a number that is not an order number
    *_cases(
        "other",
        "billing",
        ("I paid 12999 yen and the page said 11999.", None),
        ("My card ending in 40718 was charged twice.", None),
        ("The invoice should show our tax number, 83120.", None),
        ("You took 150 dollars, but the total was 120.", None),
        ("Gift card 99120 is not accepted when I pay.", None),
    ),
    *_cases(
        "other",
        "shipping",
        ("My postal code is 28013. Do you deliver there?", None),
        ("The tracking number 90417 is not recognized by the courier.", None),
        ("I have been waiting 14 days for my parcel.", None),
        ("Please deliver to number 1250 on the same street.", None),
        ("Call me on 55512 when the parcel is at the door.", None),
    ),
    *_cases(
        "other",
        "technical",
        ("I get error 50012 when I open the app.", None),
        ("The app stopped working after update 20260.", None),
        ("The page shows code 40404 and nothing else.", None),
        ("The lamp, model 31400, does not turn on.", None),
        ("Photos over 10000 KB fail to upload.", None),
    ),
    *_cases(
        "other",
        "account",
        ("The sign-in code 77310 does not work.", None),
        ("My new phone number ends in 60225. Please update my profile.", None),
        ("My customer number is 11873. Please delete my profile.", None),
        ("I have been a member since 2019 and I cannot sign in.", None),
        ("The two-step code you sent, 48826, has expired.", None),
    ),
    # --- spanish: 9 with an order number, 11 without
    *_cases(
        "spanish",
        "billing",
        ("Me habéis cobrado dos veces el pedido 48377.", "48377"),
        ("Necesito la factura del pedido 59016.", "59016"),
        ("¿Cuánto tarda en llegar un reembolso a mi tarjeta?", None),
        ("El código de descuento no ha cambiado el total.", None),
        ("¿Puedo pagar por transferencia?", None),
    ),
    *_cases(
        "spanish",
        "shipping",
        ("¿Dónde está mi pedido 62745? Tenía que llegar el lunes.", "62745"),
        ("El pedido 37281 ha llegado con una taza rota.", "37281"),
        ("El paquete no ha llegado todavía.", None),
        ("¿Hacéis envíos a Canarias?", None),
        ("Faltaba un artículo en la caja del pedido 74530.", "74530"),
    ),
    *_cases(
        "spanish",
        "technical",
        ("La aplicación se cierra al abrir el pedido 26694.", "26694"),
        ("La lámpara del pedido 53118 no se enciende.", "53118"),
        ("El buscador no encuentra nada.", None),
        ("La página se recarga sin parar.", None),
        ("Las fotos no se cargan en mi móvil.", None),
    ),
    *_cases(
        "spanish",
        "account",
        ("He olvidado mi contraseña.", None),
        ("Quiero borrar mi cuenta y todos mis datos.", None),
        ("Hice el pedido 65902 como invitado. ¿Cómo lo añado a mi perfil?", "65902"),
        ("Alguien ha entrado en mi perfil desde otro país.", None),
        ("Quita el pedido 30847 de mi historial de compras.", "30847"),
    ),
)

# Forty more, written after the four versions of the prompt were finished and used once.
FRESH: tuple[Case, ...] = (
    *_cases(
        "order",
        "billing",
        ("I still have not been paid back for order 82946.", "82946"),
        ("Order 13507 cost more than the price you advertised.", "13507"),
        ("Can I pay for order 96231 in two parts?", "96231"),
    ),
    *_cases(
        "order",
        "shipping",
        ("Order 40862 went to my old address.", "40862"),
        ("Is there any news about parcel #75119?", "75119"),
        ("The box of order 21684 was open and wet.", "21684"),
    ),
    *_cases(
        "order",
        "technical",
        ("The watch from order 87053 does not charge.", "87053"),
        ("I tap on order 32798 and the app freezes.", "32798"),
    ),
    *_cases(
        "order",
        "account",
        ("Order 69415 appears under a name that is not mine. Please correct my profile.", "69415"),
        ("Hide order 54820 from my history, my family shares the login.", "54820"),
    ),
    *_cases(
        "none",
        "billing",
        ("The amount on my receipt is not what I paid.", None),
        ("Do you accept payment on delivery?", None),
        ("I want my money back.", None),
    ),
    *_cases(
        "none",
        "shipping",
        ("My package has been stuck in customs for a week.", None),
        ("The driver left the box in the rain.", None),
        ("How much longer until it gets here?", None),
    ),
    *_cases(
        "none",
        "technical",
        ("The video on the product page has no sound.", None),
        ("My new toaster smells of burning.", None),
    ),
    *_cases(
        "none",
        "account",
        ("I want to use a different username.", None),
        ("My password is rejected although it is correct.", None),
    ),
    *_cases(
        "other",
        "billing",
        ("My bank asks about a charge of 24500 yen from you.", None),
        ("The voucher 61200 took nothing off the price.", None),
        ("I need the invoice made out to company 70815.", None),
    ),
    *_cases(
        "other",
        "shipping",
        ("I moved to postal code 46021. Can the parcel go there?", None),
        ("The courier gave me reference 38840 and nobody finds my parcel.", None),
        ("The box weighs 15000 grams and was left on the stairs, broken.", None),
    ),
    *_cases(
        "other",
        "technical",
        ("The printer I bought shows fault 60012.", None),
        ("Since version 11050 the app opens very slowly.", None),
    ),
    *_cases(
        "other",
        "account",
        ("The code 93306 to reset my password was refused.", None),
        ("My member card says 20177, but my profile shows someone else.", None),
    ),
    *_cases(
        "spanish",
        "billing",
        ("El pedido 81463 me ha salido más caro que en la web.", "81463"),
        ("Todavía no me habéis devuelto el dinero.", None),
        ("¿Me podéis enviar la factura?", None),
    ),
    *_cases(
        "spanish",
        "shipping",
        ("El pedido 90258 lleva una semana parado.", "90258"),
        ("Me ha llegado la caja abierta.", None),
        ("Han entregado el pedido 17639 en otra casa.", "17639"),
    ),
    *_cases(
        "spanish",
        "technical",
        ("La tostadora del pedido 44702 no calienta.", "44702"),
        ("La web se queda en blanco al pagar.", None),
    ),
    *_cases(
        "spanish",
        "account",
        ("No puedo entrar en mi cuenta.", None),
        ("Quiero cambiar el correo con el que me registré.", None),
    ),
)
