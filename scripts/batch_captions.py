"""Where a caption line is broken (switch "upstream"): a name stays with its noun and a phrase stays whole where the box allows. Every break has a price, and the
cheapest way through the line wins. English and Hindi in Roman letters. Nothing here knows any brand, format or film."""
import re

WIDE, WORDS = 18, 4  # letters and words that fit the box; one longer word stands alone
# These lean on the word behind them: never the last word of a group.
FORWARD = dict(en="a an the of to in on at for with from by into onto over under near my your his her its our their this that these those no not and or but so if as than very too is are was were be been am has have had will would can could should do does did don't doesn't won't can't i he she we they you it's i'm who what every each some any more one two three".split(),
               hi="ek yeh ye yah woh wo vo vah is us in un iss uss kis jis mera meri mere tera teri tere apna apni apne hamara hamari hamare humara humari humare uska uski uske iska iski iske unka unki unke koi kuch har sab saare sari poora poori poore bahut itna itni itne do teen aur lekin par magar ya toh jab tab agar kyunki nahi mat bina a an the my".split())
# These lean on the word before them: never the first word of a group.
BACK = dict(en="too either though ago".split(),
            hi="mein me main ka ki ke ko se pe par tak ne hai hain ho hoon tha thi the raha rahi rahe gaya gayi gaye wala wali wale waala waali waale bhi hi na ji toh diya diye di liya liye li kar karke hoga hogi honge sakta sakti sakte lagta lagti lage laga lagi chahiye saath andar bahar upar neeche paas".split())
bare = lambda w: re.sub(r"^\W+|\W+$", "", w).lower()
big = lambda w: bool(re.match(r"\W*[A-Z][\w']*$", w.strip(".,?!")))


def price(words, i, lang):
    """What a break before word i costs. A break after a comma or a full stop is the best there is."""
    before, after = words[i - 1], words[i]
    if before[-1] in ".,?!:;\u2026":
        return 0
    cost = 2
    if bare(before) in FORWARD.get(lang, ()): cost += 4
    if bare(after) in BACK.get(lang, ()): cost += 5
    if big(before) and i > 1: cost += 6 if big(after) else 2  # inside a name, or between a name and what it is the name of
    elif big(before) and big(after): cost += 6
    return cost


def groups(words, lang="en"):
    """The words of one line in groups, as lists of their numbers."""
    n = len(words); best = [(0, None)] + [None] * n
    for z in range(1, n + 1):
        for a in range(max(0, z - WORDS), z):
            size = sum(map(len, words[a:z]))
            if best[a] is None or z - a > 1 and size > WIDE or any(w[-1] in ".?!" for w in words[a:z - 1]):
                continue
            cost = best[a][0] + 1 + (3 if z - a == 1 and n > 1 and size < 9 else 0) + (price(words, a, lang) if a else 0)
            if best[z] is None or cost < best[z][0]: best[z] = (cost, a)
    out, z = [], n
    while z:
        a = best[z][1]; out.insert(0, list(range(a, z))); z = a
    return out
