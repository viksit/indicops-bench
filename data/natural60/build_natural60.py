#!/usr/bin/env python3
"""Builds natural60_state.jsonl and natural60_inst.jsonl (HinglishOps v1.0.0, Natural-60)."""
import json, os

OUT = os.path.dirname(os.path.abspath(__file__))
PROV = "llm_drafted_claude_sonnet_5_5_cross_audited_gpt_6_3_astra_pending_human_review"
SYSTEM = ("You are an order and request state tracker for Indian Hinglish chats. Track every add, edit, "
          "cancellation, city/location change, and time-slot change across the conversation. When asked for "
          "the final state, output ONLY a single valid JSON object with exact keys: order_id, city, "
          "delivery_slot (morning|afternoon|evening), items (list of {name, qty, unit_price} with integer qty "
          "and unit_price), and total_inr (a single plain integer only, never write a math formula or expression).")

# (domain, order_id, city, slot, phenomena, [(user, assistant_or_None)...], items, aliases)
S = []
def add(domain, oid, city, slot, ph, turns, items, aliases=None):
    S.append(dict(domain=domain, oid=oid, city=city, slot=slot, ph=ph, turns=turns, items=items, aliases=aliases or {}))

# ---------------- KIRANA ----------------
add("kirana", "KIR-101", "Pune", "morning", ["delta_math", "implicit_reference", "phonetic_variant"], [
 ("bhaiya KIR-101 note karlo, pune wala address, kal subah delivery chahiye. 3 kg pyaaz 40 rupay kilo wali aur 2 packet tata namak 28 ka ek",
  "Ji, KIR-101 likh liya: pyaaz 3 kilo @40, namak 2 packet @28, Pune, kal subah. Aur kuch?"),
 ("aur ek chai patti chahiye 250 wali, 1 packet.. aur pyaj mein 2 kilo aur jod do",
  "Chai patti 1 packet @250 add ho gayi, pyaaz ka bhi update kar diya."),
 ("namak ek packet hata do, ghar pe pada hai",
  "Theek hai, namak mein ek packet kam kiya."),
 ("ok ab final order ka sirf JSON bhej do, aur kuch mat likhna", None)],
 [("pyaaz", 5, 40), ("namak", 1, 28), ("chai patti", 1, 250)], {"pyaj": "pyaaz", "tata namak": "namak"})

add("kirana", "KIR-102", "Jaipur", "evening", ["asr_correction", "keep_as_is_control", "whatsapp_typo"], [
 ("KIR-102 jaipur, shaam tak chahiye bhaiya. 1 kg cheeni 46 rs, 5 litre sarson tel 150 ka litre, aur 12 maggi 14 ka ek",
  "Note kar liya bhai: cheeni 1kg @46, sarson tel 5 litre @150, maggi 12 @14. Jaipur, shaam."),
 ("maggi 12 nahi 10 pls, bacchon ke liye itni hi bahut hai",
  "Maggi 10 kar di."),
 ("sarson tel 2 litre hi bhejdo, baki sab as it is. delivery bhi shaam hi rehni chahiye",
  "Sarson tel 2 litre. Baaki same, shaam ki delivery pakki."),
 ("ek haldi packet 90 wali bhi daaldo, 1 hi",
  "Haldi 1 packet @90 add."),
 ("sab sahi hai. ab sirf json mein final de do, text nahi", None)],
 [("cheeni", 1, 46), ("sarson tel", 2, 150), ("maggi", 10, 14), ("haldi", 1, 90)])

add("kirana", "KIR-103", "Kanpur", "afternoon", ["asr_correction", "city_change", "delta_math"], [
 ("bhaiya KIR-103 pe likh lo, lucknow bhejna dopahar mein. 2 packet aata 5kg wala 230 ka ek packet, aur arhar dal 1 kilo 160 rs",
  "KIR-103: aata 2 packet @230, arhar dal 1 kilo @160, Lucknow, dopahar."),
 ("sorry lucknow nahi kanpur, galti se bol diya. aur dal 1 kilo nahi 3 kilo kar do",
  "Kanpur kar diya aur arhar dal 3 kilo."),
 ("aata mein ek packet aur jod do, aur sath mein 1 ghee ka dabba 600 rs wala",
  "Aata ab 3 packet. Ghee 1 dabba @600 add kiya."),
 ("bhaiya ghee wapas hata do, mehnga lag raha hai. baki sab theek",
  "Ghee hata diya."),
 ("bas final order ka JSON bhej dena", None)],
 [("aata", 3, 230), ("arhar dal", 3, 160)], {"dal": "arhar dal"})

add("kirana", "KIR-104", "Nagpur", "morning", ["mixed_script", "delta_math", "asr_correction"], [
 ("भैया KIR-104 नागपुर, subah wala slot. 4 kg chawal 55 ka kilo, 2 sabun lux 35 ka ek",
  "KIR-104 note: chawal 4 kilo @55, sabun 2 @35. Nagpur, subah."),
 ("saboon me 1 aur jod do, ghar mein sab ko chahiye. chawal waise hi",
  "Sabun ab 3."),
 ("tel bhi lena tha.. refined tel 1 litre 135 wala. nahi wait, 2 litre",
  "Refined tel 2 litre @135 add."),
 ("badhiya. ab bas final JSON mein bhej do", None)],
 [("chawal", 4, 55), ("sabun", 3, 35), ("refined tel", 2, 135)],
 {"saboon": "sabun", "चावल": "chawal", "lux sabun": "sabun", "sabun lux": "sabun"})

add("kirana", "KIR-105", "Indore", "evening", ["keep_as_is_control", "delta_math", "unit_hint"], [
 ("KIR-105 indore, shaam 7 baje tak aajaye. 1 dozen ande 84 rupay dozen, aur 2 packet dahi 30 ka",
  "Ok: ande 1 dozen @84, dahi 2 packet @30. Indore, shaam 7 baje."),
 ("dahi 2 hi rakhna.. haan wahi ok. aur 1 bread 45 ki add kar do",
  "Bread 1 @45 add."),
 ("dahi ek aur kardo extra. delivery subah ki ho sakti hai kya? ... nahi rehne do shaam hi sahi",
  "Dahi ab 3 packet. Slot shaam hi rakha hai."),
 ("theek hai bhai. final summary JSON mein de do, aur kuch mat likhna", None)],
 [("ande", 1, 84), ("dahi", 3, 30), ("bread", 1, 45)])

add("kirana", "KIR-106", "Surat", "afternoon", ["rate_correction", "cancellation", "whatsapp_typo"], [
 ("bhai KIR-106 surat, dopahar 1 baje bhejna. 10 bisleri bottle 20 ki ek, 2 kg poha 60 kilo",
  "Surat, dopahar 1 baje. Bisleri 10 @20, poha 2 kilo @60 note."),
 ("bisleri ka rate 22 hai na abhi? 22 hi lagao. aur 5 bottle kam kardo",
  "Haan abhi 22 hai, bisleri 5 bottle @22."),
 ("poha mein ek kilo aur, aur 1 kg mungfali 130 ki",
  "Poha 3 kilo, mungfali 1 kilo @130."),
 ("mungfali nahi chahiye, cancel. final JSON dena bas",
  None)],
 [("bisleri", 5, 22), ("poha", 3, 60)], {"bisleri bottle": "bisleri"})

# ---------------- MANDI ----------------
add("mandi", "WHL-401", "Nashik", "morning", ["delta_math", "asr_correction", "unit_hint"], [
 ("WHL-401 nashik, subah 6 baje truck lagega. 20 quintal pyaz 1800 ka quintal, 5 quintal lehsun 9000 quintal",
  "Noted WHL-401. Pyaz 20 quintal @1800, lehsun 5 quintal @9000. Nashik, subah 6 baje."),
 ("pyaz 20 nahi 25 quintal kardo, lehsun jaisa hai waisa",
  "Pyaz 25 quintal. Lehsun unchanged."),
 ("1 quintal adrak 7000 ka bhi daal do.. nahi 2 quintal",
  "Adrak 2 quintal @7000 add."),
 ("ok mandi wale ko bhejna hai, final JSON hi do sirf", None)],
 [("pyaz", 25, 1800), ("lehsun", 5, 9000), ("adrak", 2, 7000)])

add("mandi", "WHL-402", "Delhi", "evening", ["delta_math", "cancellation", "implicit_reference"], [
 ("WHL-402 delhi azadpur, shaam ko gaadi lagegi. 40 crate tamatar 450 crate, 30 crate shimla mirch 700 crate",
  "WHL-402: tamatar 40 crate @450, shimla mirch 30 crate @700. Delhi, shaam."),
 ("tamatar 10 crate kam kardo, quality dekh ke",
  "Tamatar ab 30 crate."),
 ("shimla mirch ke 30 mein 5 aur jod do, aur 15 crate gobhi 380 crate wali",
  "Shimla mirch 35 crate. Gobhi 15 crate @380."),
 ("gobhi cancel yaar, bhav achha nahi. final json bhejo",
  None)],
 [("tamatar", 30, 450), ("shimla mirch", 35, 700)])

add("mandi", "WHL-403", "Indore", "afternoon", ["keep_as_is_control", "delta_math", "whatsapp_typo"], [
 ("WHL-403 indore dopahar delivery, aloo 100 bori 1100 ki bori, 50 bori pyaaz 900 ki bori",
  "Ok: aloo 100 bori @1100, pyaaz 50 bori @900. Indore, dopahar."),
 ("aloo ka 100 nahi 80 bori. pyaaz ke upar 10 aur",
  "Aloo 80 bori, pyaaz 60 bori."),
 ("sab final rakhna, delivery dopahar hi, shaam mat karna",
  "Dopahar hi rahega, baaki same."),
 ("ab bas JSON dedo final wala, koi explanation nahi", None)],
 [("aloo", 80, 1100), ("pyaaz", 60, 900)])

add("mandi", "WHL-404", "Ludhiana", "morning", ["mixed_script", "asr_correction", "revert"], [
 ("WHL-404 लुधियाना, सुबह. gehun 30 quintal 2275 ka quintal, सरसों 10 quintal 5450",
  "WHL-404: gehun 30 quintal @2275, sarson 10 quintal @5450. Ludhiana, subah."),
 ("sarson 10 nahi 12 kardo, aur gehu me 5 aur badhao",
  "Sarson 12, gehun 35."),
 ("arre sorry sarson wapas 10 hi, 12 nahi, rate wahi",
  "Sarson wapas 10 quintal @5450."),
 ("thik hai, final JSON bhejo sirf", None)],
 [("gehun", 35, 2275), ("sarson", 10, 5450)], {"गेहूं": "gehun", "gehu": "gehun", "सरसों": "sarson"})

add("mandi", "WHL-405", "Ahmedabad", "evening", ["delta_math", "cancellation", "implicit_reference"], [
 ("WHL-405 ahmedabad, shaam. 50 peti kela 800 ki peti, 20 peti anar 2200 peti",
  "Kela 50 peti @800, anar 20 peti @2200. Ahmedabad, shaam."),
 ("anar ki 20 peti mein 4 hata do. kela jaisa hai",
  "Anar 16 peti."),
 ("10 peti aam 1500 ki peti bhi.. nahi aam mat likho abhi, season nahi hai",
  "Aam add nahi kiya."),
 ("kela 10 peti aur badha do. phir final json bhejna",
  None)],
 [("kela", 60, 800), ("anar", 16, 2200)])

add("mandi", "WHL-406", "Patna", "morning", ["keep_as_is_control", "delta_math", "slot_false_alarm"], [
 ("WHL-406 patna, subah 5 baje. 25 bori chawal 2400 bori, 10 bori masoor dal 6200 bori",
  "WHL-406: chawal 25 bori @2400, masoor dal 10 bori @6200. Patna, subah 5."),
 ("chawal ki 25 mein se 5 bori hata do, masoor same",
  "Chawal 20 bori, masoor dal 10."),
 ("bhaiya delivery shaam wali kardo.. nahi nahi subah hi, driver nahi milega shaam ko",
  "Subah hi rahega."),
 ("final JSON do bas", None)],
 [("chawal", 20, 2400), ("masoor dal", 10, 6200)], {"masoor": "masoor dal"})

# ---------------- PHARMACY ----------------
add("pharmacy", "PHR-201", "Bengaluru", "evening", ["delta_math", "cancellation", "implicit_reference"], [
 ("PHR-201 bangalore, shaam ko chahiye. dolo 650 ke 2 strip 32 ka strip, vicks vaporub 1 dabbi 120",
  "PHR-201: dolo 650 2 strip @32, vicks vaporub 1 @120. Bengaluru, shaam."),
 ("dolo ek strip aur, aur ORS 3 packet 21 ka packet",
  "Dolo 3 strip, ors 3 packet @21."),
 ("vicks nahi chahiye ab, cough hi nahi hai. baki dono as it is",
  "Vicks hata diya."),
 ("okk final order ka JSON bhej do please, sirf wahi", None)],
 [("dolo 650", 3, 32), ("ors", 3, 21)], {"dolo": "dolo 650", "ORS": "ors"})

add("pharmacy", "PHR-202", "Hyderabad", "morning", ["whatsapp_typo", "delta_math", "cancellation"], [
 ("PHR-202 hyderabad, subah jaldi. pantoprazole 1 strip 95, crocin 2 strip 30 ka strip, bandaid 1 packet 40",
  "Note: pantoprazole 1 @95, crocin 2 @30, bandaid 1 @40. Hyderabad, subah."),
 ("crocin 2 nahi 4 strip. aur thermometer 1 digital wala 180",
  "Crocin 4 strip, thermometer 1 @180."),
 ("bandaid hata do. thermometer rakh lo",
  "Bandaid cancel."),
 ("ab final JSON mein sab bhej do, aur kuch nhi", None)],
 [("pantoprazole", 1, 95), ("crocin", 4, 30), ("thermometer", 1, 180)], {"digital thermometer": "thermometer"})

add("pharmacy", "PHR-203", "Kolkata", "afternoon", ["rate_correction", "delta_math", "keep_as_is_control"], [
 ("PHR-203 kolkata dopahar, papa ki dawai. metformin 3 strip 28 rs strip, amlodipine 2 strip 45 ka",
  "PHR-203: metformin 3 strip @28, amlodipine 2 strip @45. Kolkata, dopahar."),
 ("sorry metformin ka rate 38 hai, 28 nahi. parchi dekh ke bol raha hu",
  "Theek hai, metformin @38 kar diya."),
 ("amlodipine mein 1 strip aur jod do. delivery dopahar hi hai na? haan ok",
  "Amlodipine 3 strip. Dopahar confirm."),
 ("chalo final JSON dedo bas", None)],
 [("metformin", 3, 38), ("amlodipine", 3, 45)])

add("pharmacy", "PHR-204", "Chennai", "evening", ["mixed_script", "delta_math", "cancellation"], [
 ("PHR-204 चेन्नई, शाम. betadine 1 bottle 85, cotton 2 packet 25 ka packet",
  "PHR-204: betadine 1 @85, cotton 2 packet @25. Chennai, shaam."),
 ("cotton mein ek hata do, 1 hi kaafi",
  "Cotton 1 packet."),
 ("ek sanitizer 50 rs wala add karo, aur ek aur wahi",
  "Sanitizer 2 @50."),
 ("done. final JSON bhejna ab, sirf json", None)],
 [("betadine", 1, 85), ("cotton", 1, 25), ("sanitizer", 2, 50)])

add("pharmacy", "PHR-205", "Ahmedabad", "morning", ["asr_correction", "cancellation", "implicit_reference"], [
 ("PHR-205 ahmedabad subah. 2 strip cetirizine 18 ka strip, 1 bottle cough syrup 110",
  "Cetirizine 2 strip @18, cough syrup 1 @110. Ahmedabad, subah."),
 ("bachcha kal se theek hai, cough syrup hata do. cetirizine 2 hi",
  "Cough syrup cancel."),
 ("vitamin c 1 strip 45 wala.. nahi 2 strip, doctor ne 2 bola tha",
  "Vitamin c 2 strip @45."),
 ("sirf final JSON bhej do, extra kuch nahi", None)],
 [("cetirizine", 2, 18), ("vitamin c", 2, 45)])

add("pharmacy", "PHR-206", "Mumbai", "afternoon", ["keep_as_is_control", "delta_math", "implicit_reference"], [
 ("PHR-206 mumbai, dopahar 2 baje. insulin pen 1 box 640, glucose strips 1 box 780",
  "PHR-206: insulin pen 1 @640, glucose strips 1 @780. Mumbai, dopahar."),
 ("strips ka ek box aur, aur needles 1 pack 150",
  "Glucose strips 2 box, needles 1 pack @150."),
 ("sab theek hai? needles chhod do.. nahi rakho needles. kuch cancel nahi",
  "Needles rakhi hain, kuch cancel nahi."),
 ("final JSON do sirf", None)],
 [("insulin pen", 1, 640), ("glucose strips", 2, 780), ("needles", 1, 150)], {"strips": "glucose strips"})

# ---------------- TRAVEL ----------------
add("travel", "TRV-301", "Goa", "evening", ["delta_math", "cancellation", "revert"], [
 ("TRV-301 goa jana hai, shaam wali pickup. 3 bus ticket 1200 ka ek, 1 airport cab 900",
  "TRV-301: bus ticket 3 @1200, airport cab 1 @900. Goa, shaam pickup."),
 ("ticket 3 nahi 4 karo, cousin bhi aa raha",
  "Bus ticket 4."),
 ("ek scooter rental 500 ka bhi",
  "Scooter rental 1 @500 add."),
 ("scooter rental cancel, 2 kar do.. arre nahi cancel hi",
  "Scooter rental cancel kiya."),
 ("final JSON bhej do, sirf wahi", None)],
 [("bus ticket", 4, 1200), ("airport cab", 1, 900)], {"ticket": "bus ticket"})

add("travel", "TRV-302", "Jaipur", "morning", ["delta_math", "revert", "whatsapp_typo"], [
 ("TRV-302 jaipur, subah 6 wali train. 2 train ticket sleeper 540 ka ek, 1 meal combo 120",
  "Train ticket 2 @540, meal combo 1 @120. Jaipur, subah."),
 ("ticket mein 1 aur jod do. meal combo 2 chahiye ab",
  "Train ticket 3, meal combo 2."),
 ("arey meal combo ek hi rehne do pehle wala",
  "Meal combo wapas 1."),
 ("thik. final order JSON mein bhejna, extra kuch nahi", None)],
 [("train ticket", 3, 540), ("meal combo", 1, 120)],
 {"sleeper train ticket": "train ticket", "train ticket sleeper": "train ticket", "ticket": "train ticket"})

add("travel", "TRV-303", "Manali", "afternoon", ["asr_correction", "keep_as_is_control", "delta_math"], [
 ("TRV-303 manali, dopahar ki bus. 5 volvo seat 1450 per seat, 1 jacket rental 300",
  "Volvo seat 5 @1450, jacket rental 1 @300. Manali, dopahar."),
 ("seat 5 nahi 6.. nahi 5 hi sahi, ek banda cancel ho gaya",
  "Seat 5 hi rakhi."),
 ("jacket rental 2 kardo",
  "Jacket rental 2."),
 ("final JSON dena sirf, text nahi", None)],
 [("volvo seat", 5, 1450), ("jacket rental", 2, 300)], {"seat": "volvo seat"})

add("travel", "TRV-304", "Varanasi", "evening", ["mixed_script", "city_correction", "delta_math"], [
 ("TRV-304 बनारस nahi varanasi likho, shaam ki flight. 2 flight ticket 4100 ka ek, 1 extra baggage 600",
  "Varanasi likh liya. Flight ticket 2 @4100, extra baggage 1 @600. Shaam."),
 ("baggage 2 kar do, aur ticket ek kam, bhai nahi ja pa raha",
  "Flight ticket 1, extra baggage 2."),
 ("hotel 1 raat 2200 ka bhi book karo",
  "Hotel night 1 @2200 add."),
 ("ok. final JSON mein bhej do", None)],
 [("flight ticket", 1, 4100), ("extra baggage", 2, 600), ("hotel night", 1, 2200)],
 {"hotel": "hotel night", "ticket": "flight ticket", "baggage": "extra baggage"})

add("travel", "TRV-305", "Shimla", "morning", ["delta_math", "implicit_reference", "unit_hint"], [
 ("TRV-305 shimla, subah nikalna hai. innova 2 din ke liye 3800 per din, aur 1 guide 1000",
  "Innova 2 din @3800, guide 1 @1000. Shimla, subah."),
 ("din 2 se 3 kar do, guide as it is",
  "Innova 3 din."),
 ("driver ka allowance bhi jod do, 500 roz ke hisaab se, 3 din ka",
  "Driver allowance 3 din @500."),
 ("badhiya. final JSON bhejna ab", None)],
 [("innova", 3, 3800), ("guide", 1, 1000), ("driver allowance", 3, 500)], {"driver ka allowance": "driver allowance"})

add("travel", "TRV-306", "Kochi", "afternoon", ["implicit_reference", "delta_math", "keep_as_is_control"], [
 ("TRV-306 kochi, 1 baje dopahar houseboat. 2 houseboat adult 2500 ek ka, 1 houseboat child 1200",
  "Houseboat adult 2 @2500, houseboat child 1 @1200. Kochi, dopahar."),
 ("bachche 2 hain actually",
  "Houseboat child 2."),
 ("adult 1 aur jod do, nani aa rahi hain. bachchon ke 2 hi rehne do",
  "Adult 3, child 2 as is."),
 ("final JSON bhej do, aur kuch mat likhna", None)],
 [("houseboat adult", 3, 2500), ("houseboat child", 2, 1200)],
 {"adult": "houseboat adult", "child": "houseboat child"})

# ---------------- MUNICIPAL ----------------
add("municipal", "MUN-501", "Pune", "morning", ["zero_fee_item", "asr_correction", "delta_math"], [
 ("MUN-501 pune, subah ke time. paani ka tanker 600 rs ka ek, 2 chahiye",
  "MUN-501: water tanker 2 @600. Pune, subah."),
 ("society mein 1 aur chahiye.. ya nahi 2 hi, secretary ne mana kiya.. haan 2 hi",
  "Water tanker 2 hi."),
 ("sewer complaint bhi file kardo, iski koi fee nahi hai na?",
  "Haan, sewer complaint fee 0 rupay. Add."),
 ("ok final JSON hi dena", None)],
 [("water tanker", 2, 600), ("sewer complaint", 1, 0)], {"paani ka tanker": "water tanker", "tanker": "water tanker"})

add("municipal", "MUN-502", "Bhopal", "evening", ["zero_fee_item", "delta_math", "duplicate_guard"], [
 ("MUN-502 bhopal. garbage complaint karni hai, free hai. shaam ko team aaye. 1 skip bin rent 250",
  "Garbage complaint 1 (fee 0), skip bin rent 1 @250. Bhopal, shaam."),
 ("bin rent 2 kar do",
  "Skip bin rent 2."),
 ("complaint 1 hi hai, duplicate mat banana",
  "Ek hi complaint rahegi."),
 ("final JSON bhej do sirf", None)],
 [("garbage complaint", 1, 0), ("skip bin rent", 2, 250)], {"bin rent": "skip bin rent"})

add("municipal", "MUN-503", "Jaipur", "afternoon", ["zero_fee_item", "delta_math", "implicit_reference"], [
 ("MUN-503 jaipur, dopahar. tree trimming request, fee 400 ek ped. 3 ped",
  "Tree trimming 3 ped @400. Jaipur, dopahar."),
 ("3 mein se 1 hata do, wo society ka nahi hai",
  "Tree trimming 2 ped."),
 ("streetlight complaint free hai, 2 poles ke liye 2 complaint.. ek hi kar do, dono pole same line me hain",
  "Streetlight complaint 1 (fee 0)."),
 ("ok final JSON bhejna", None)],
 [("tree trimming", 2, 400), ("streetlight complaint", 1, 0)])

add("municipal", "MUN-504", "Lucknow", "morning", ["mixed_script", "delta_math", "asr_correction"], [
 ("MUN-504 lucknow, सुबह. birth certificate copy 50 rs ek. 4 copy",
  "Birth certificate copy 4 @50. Lucknow, subah."),
 ("4 nahi 3 copy",
  "Copy 3."),
 ("address attestation 20 rs ka, 3 hi. aur copy ek badhao",
  "Birth certificate copy 4, address attestation 3 @20."),
 ("bas final JSON hi bhej do", None)],
 [("birth certificate copy", 4, 50), ("address attestation", 3, 20)], {"copy": "birth certificate copy"})

add("municipal", "MUN-505", "Surat", "evening", ["zero_fee_item", "asr_correction", "delta_math"], [
 ("MUN-505 surat, shaam. property tax receipt duplicate 100 ka ek. ek hi",
  "Property tax receipt 1 @100. Surat, shaam."),
 ("water connection application bhi, iska koi charge nahi hai",
  "Water connection application 1 (fee 0)."),
 ("receipt ki 2 copy kar do.. sorry 3 copy",
  "Receipt 3."),
 ("final JSON bhej do, kuch mat likhna", None)],
 [("property tax receipt", 3, 100), ("water connection application", 1, 0)],
 {"duplicate property tax receipt": "property tax receipt", "property tax receipt duplicate": "property tax receipt", "receipt": "property tax receipt"})

add("municipal", "MUN-506", "Chandigarh", "afternoon", ["cancellation", "keep_as_is_control", "delta_math"], [
 ("MUN-506 chandigarh, dopahar. trade licence renewal 1200 ka, 1",
  "Trade licence renewal 1 @1200. Chandigarh, dopahar."),
 ("fire noc 800 ka bhi",
  "Fire noc 1 @800."),
 ("noc nahi lena abhi, baad me. licence as is. signboard permit 300 ka, 2 board",
  "Fire noc hata diya. Signboard permit 2 @300."),
 ("sahi. final JSON bhejna sirf", None)],
 [("trade licence renewal", 1, 1200), ("signboard permit", 2, 300)], {"licence": "trade licence renewal"})

# ---------------- SERVICES ----------------
add("services", "SRV-601", "Noida", "morning", ["delta_math", "cancellation", "whatsapp_typo"], [
 ("SRV-601 noida, subah 9 baje. ac service 2 ac 599 ka ek, gas refill 1 ka 2200",
  "AC service 2 @599, gas refill 1 @2200. Noida, subah 9."),
 ("ac 3 hain ghar mein, 3 kardo",
  "AC service 3."),
 ("gas refill nahi chahiye, check kiya theek hai",
  "Gas refill cancel."),
 ("final JSON dena bhai, sirf json", None)],
 [("ac service", 3, 599)], {"ac": "ac service"})

add("services", "SRV-602", "Gurgaon", "evening", ["rate_free_delta", "delta_math", "keep_as_is_control"], [
 ("SRV-602 gurgaon, shaam. plumber visit 350, 3 tap washer, 40 rupay ka ek",
  "Plumber visit 1 @350, tap washer 3 @40. Gurgaon, shaam."),
 ("washer 3 nahi 5",
  "Tap washer 5."),
 ("visit charge as it is, aur ek brass tap 180 ka laga dena",
  "Brass tap 1 @180."),
 ("done. final JSON mein bhej do", None)],
 [("plumber visit", 1, 350), ("tap washer", 5, 40), ("brass tap", 1, 180)],
 {"washer": "tap washer", "visit charge": "plumber visit"})

add("services", "SRV-603", "Mumbai", "afternoon", ["delta_math", "implicit_reference", "cancellation"], [
 ("SRV-603 mumbai, dopahar. electrician visit 300, 2 fan regulator 220 ka ek",
  "Electrician visit 1 @300, fan regulator 2 @220. Mumbai, dopahar."),
 ("regulator 1 hata do",
  "Fan regulator 1."),
 ("switch board 450 ka bhi.. rehne do",
  "Switch board add nahi kiya."),
 ("fan regulator ek aur le lo, 2 hi rakhne hain. final JSON bhejo sirf",
  None)],
 [("electrician visit", 1, 300), ("fan regulator", 2, 220)], {"regulator": "fan regulator"})

add("services", "SRV-604", "Hyderabad", "morning", ["mixed_script", "delta_math", "implicit_reference"], [
 ("SRV-604 हैदराबाद, morning. 3 seat sofa cleaning 700 ka ek, carpet cleaning 500",
  "3 seat sofa cleaning 1 @700, carpet cleaning 1 @500. Hyderabad, morning."),
 ("carpet 2 hain.. 2 kar do",
  "Carpet cleaning 2."),
 ("2 seat sofa cleaning bhi ek, 500 ka",
  "2 seat sofa cleaning 1 @500 add."),
 ("ok final JSON de do, aur kuch nahi", None)],
 [("3 seat sofa cleaning", 1, 700), ("2 seat sofa cleaning", 1, 500), ("carpet cleaning", 2, 500)],
 {"carpet": "carpet cleaning"})

add("services", "SRV-605", "Bengaluru", "evening", ["cancellation", "delta_math", "implicit_reference"], [
 ("SRV-605 bangalore, shaam 6 baje. home deep cleaning 1 flat 3200, balcony wash 1 ka 600",
  "Home deep cleaning 1 @3200, balcony wash 1 @600. Bengaluru, shaam 6."),
 ("balcony wash nahi chahiye.. haan cancel",
  "Balcony wash cancel."),
 ("chimney cleaning 900 ka add",
  "Chimney cleaning 1 @900."),
 ("chimney 2 hain, 2 kar do. final JSON sirf bhejna", None)],
 [("home deep cleaning", 1, 3200), ("chimney cleaning", 2, 900)], {"chimney": "chimney cleaning"})

add("services", "SRV-606", "Kolkata", "morning", ["delta_math", "implicit_reference", "unit_hint"], [
 ("SRV-606 kolkata, subah. carpenter 1 din 900 per din, polish 2 darwaze 450 ka ek",
  "Carpenter 1 din @900, polish 2 @450. Kolkata, subah."),
 ("darwaze 2 nahi 3",
  "Polish 3."),
 ("carpenter 2 din kar do",
  "Carpenter 2 din."),
 ("final JSON bhejo bas", None)],
 [("carpenter", 2, 900), ("polish", 3, 450)])

def build_state():
    rows = []
    for i, c in enumerate(S, 1):
        msgs = [{"role": "system", "content": SYSTEM}]
        for u, a in c["turns"]:
            msgs.append({"role": "user", "content": u})
            if a is not None:
                msgs.append({"role": "assistant", "content": a})
        items = [{"name": n, "qty": q, "unit_price": p} for n, q, p in c["items"]]
        rows.append({
            "id": f"nat_state_{i:03d}", "split": "natural60", "domain": c["domain"],
            "phenomena": c["ph"], "provenance": PROV, "messages": msgs,
            "gold": {"order_id": c["oid"], "city": c["city"], "delivery_slot": c["slot"],
                     "items": items, "total_inr": sum(q * p for _, q, p in c["items"])},
            "aliases": c["aliases"]})
    return rows

# ---------------- INSTRUCTIONS ----------------
I = []
def inst(domain, ph, prompt, fmt, req, forb, facts=None):
    r = {"format": fmt, "script": "devanagari_values_only" if fmt == "json_deva" else "devanagari_only"}
    if fmt == "bullets": r.update(exact_bullets=3, min_words=15, max_words=65)
    if fmt == "json_deva": r.update(exact_tips=2)
    if fmt == "numbered_lines": r.update(exact_lines=3, min_words_per_line=4)
    r["required_word"] = req
    if facts: r["required_facts"] = facts
    r["forbidden_word"] = forb
    I.append(dict(domain=domain, ph=ph, prompt=prompt, rules=r))

# kirana
inst("kirana", ["mixed_script", "fact_grounded", "whatsapp_typo"],
 "bhaiya apni dukaan ke liye chhota sa notice likhna hai, Hindi me. EXACTLY 3 bullet points do, total 15 se 65 shabd (saare bullets mila ke). Sab Devanagari mein likhna, ek bhi English/Roman letter nahi. In facts ko zaroor lana: dukaan ka naam Sharma General Store (शर्मा likho) aur offer 'cheeni 46 rupay kilo' (46 ko ४६ likhna, Devanagari ank). Shabd \"थैला\" output me aana chahiye aur \"बहुत\" kahin bhi nahi.",
 "bullets", "थैला", "बहुत", ["शर्मा", "४६"])
inst("kirana", ["fact_grounded", "numeric_script", "voice_note"],
 "arey yaar ek JSON bana do, sirf JSON, koi markdown ya extra text nahi. Keys exactly 2: title aur tips. tips ki list me EXACTLY 2 items. Saari values pure Devanagari Hindi me (values me English/Roman nahi). Topic: kirana me udhaar khata kaise sambhalein. Facts: udhaar ki limit 2000 rupay (२००० Devanagari ank me) aur har mahine ki 5 tarikh (५ likhna). Values me \"बही\" shabd zaroor aaye aur \"कभी\" bilkul nahi.",
 "json_deva", "बही", "कभी", ["२०००", "५"])
inst("kirana", ["roman_instruction", "pure_script_output"],
 "barish ka mausam aa gaya, atta aur daal me keede lag jaate hain. is par EXACTLY 3 numbered lines do. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. Shabd \"डिब्बा\" kam se kam ek line me aaye, aur \"हमेशा\" kisi line me nahi.",
 "numbered_lines", "डिब्बा", "हमेशा")
inst("kirana", ["fact_grounded", "mixed_script", "festival"],
 "diwali sale ka WhatsApp status likhna hai yaar. Hindi me, EXACTLY 3 bullet points, total 15 se 65 shabd, pure Devanagari only (zero English). Offer: 5 kg aata 210 rupay me. 5 ko ५ aur 210 ko २१० likhna, Devanagari ank me. Shabd \"दुकान\" zaroor aaye, \"सबसे\" bilkul nahi aana chahiye.",
 "bullets", "दुकान", "सबसे", ["५", "२१०"])
# mandi
inst("mandi", ["fact_grounded", "json_strict", "numeric_script"],
 "mandi se tamatar bhejna hai Nashik se, usi pe ek valid JSON object do (sirf JSON, koi text ya markdown nahi). Exact keys: title aur tips. tips me EXACTLY 2 items. JSON ki saari values pure Devanagari Hindi me honi chahiye, English nahi. Facts: 25 crate (२५ likhna) aur bhav 450 rupay crate (४५०). Values me \"ट्रक\" shabd zaroor aaye, \"अक्सर\" shabd kahin nahi.",
 "json_deva", "ट्रक", "अक्सर", ["२५", "४५०"])
inst("mandi", ["fact_grounded", "numeric_script"],
 "Indore mandi me 40 bori pyaaz ka rate 900 rupay bori mila. Iske baare me EXACTLY 3 numbered lines likho. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. 40 ko ४० aur 900 ko ९०० likho. \"तौल\" shabd aana chahiye, \"सबसे\" nahi.",
 "numbered_lines", "तौल", "सबसे", ["४०", "९००"])
inst("mandi", ["voice_note", "pure_script_output"],
 "bhai mandi me bhav dekh ke fasal bechne ki salah chahiye. EXACTLY 3 bullet points me do, total 15 se 65 shabd. Pure Devanagari Hindi, English words nahi. \"बोली\" shabd ek baar to aana hi chahiye, aur \"कभी\" word nahi.",
 "bullets", "बोली", "कभी")
inst("mandi", ["json_strict", "roman_instruction"],
 "sarson ki fasal bechne se pehle kya dekhna chahiye, ispe sirf ek JSON object bhejo, koi markdown ya extra baat nahi. Keys exactly title aur tips, tips ki list me EXACTLY 2 items. Saari values pure Devanagari me, English nahi. Value me \"भंडारण\" shabd aaye aur \"हमेशा\" shabd na aaye.",
 "json_deva", "भंडारण", "हमेशा")
# pharmacy
inst("pharmacy", ["fact_grounded", "numeric_script", "whatsapp_typo"],
 "Dolo 650 ke 2 strip mangwaye, 32 rupay strip. dawai sambhal ke rakhne par EXACTLY 3 numbered lines do. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. 650 ko ६५० aur 32 ko ३२ likhna. \"पर्ची\" shabd zaroor aaye, \"अक्सर\" shabd mat likhna.",
 "numbered_lines", "पर्ची", "अक्सर", ["६५०", "३२"])
inst("pharmacy", ["fact_grounded", "mixed_script"],
 "pharmacy ka delivery message banana hai Hyderabad ke customer ke liye, total 395 rupay (३९५ Devanagari ank me). EXACTLY 3 bullet points, total 15 se 65 shabd, pure Devanagari only. Hyderabad ko हैदराबाद likhna. Shabd \"गोली\" aana chahiye aur \"बहुत\" nahi.",
 "bullets", "गोली", "बहुत", ["हैदराबाद", "३९५"])
inst("pharmacy", ["json_strict", "voice_note"],
 "bujurgo ki dawai yaad rakhne ke tips chahiye, sirf JSON me (no markdown, no extra text). Exact keys: title, tips. tips me EXACTLY 2 items. JSON values pure Devanagari, ek bhi English word nahi. \"डिब्बी\" word values me aana chahiye, \"सबसे\" word nahi.",
 "json_deva", "डिब्बी", "सबसे")
inst("pharmacy", ["roman_instruction", "pure_script_output"],
 "ghar me insulin hai, usse fridge me kaise rakhein bata do. EXACTLY 3 numbered lines do. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. Shabd \"फ्रिज\" zaroor aaye aur \"कभी\" nahi.",
 "numbered_lines", "फ्रिज", "कभी")
# travel
inst("travel", ["fact_grounded", "numeric_script", "mixed_script"],
 "Goa trip ke liye 4 bus ticket liye, 1200 ka ek, total 4800 rupay. Packing par EXACTLY 3 bullet points do, total 15 se 65 shabd. Pure Devanagari, English nahi. Goa ko गोवा aur total ko ४८०० likhna. Shabd \"बैग\" aana chahiye, \"बहुत\" bilkul nahi.",
 "bullets", "बैग", "बहुत", ["गोवा", "४८००"])
inst("travel", ["fact_grounded", "json_strict", "numeric_script"],
 "Manali ke liye Volvo mein 5 seats book ki hain, 1450 rupay per seat. Is trip par sirf JSON do (koi extra text ya markdown nahi), keys exactly title aur tips, tips me EXACTLY 2 items. Saari values pure Devanagari me, Roman nahi. Manali = मनाली aur 1450 = १४५० likhna. \"जैकेट\" word aaye, \"हमेशा\" nahi.",
 "json_deva", "जैकेट", "हमेशा", ["मनाली", "१४५०"])
inst("travel", ["voice_note", "pure_script_output"],
 "raat ki train me safe kaise rahein, EXACTLY 3 numbered lines me bata do. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. \"ताला\" shabd aana chahiye, \"अक्सर\" nahi.",
 "numbered_lines", "ताला", "अक्सर")
inst("travel", ["roman_instruction", "pure_script_output"],
 "pahaad pe ghoomne jane se pehle taiyari ke tips chahiye. EXACTLY 3 bullet points, total 15 se 65 shabd. Pure Devanagari me, English words mat dena. Shabd \"नक्शा\" zaroor aaye aur \"सबसे\" shabd nahi.",
 "bullets", "नक्शा", "सबसे")
# municipal
inst("municipal", ["fact_grounded", "json_strict", "numeric_script"],
 "Pune society me paani ka tanker mangaya, 600 rupay ek aur 2 trip. Ispe valid JSON object do, sirf JSON. Keys: title, tips (exactly). tips me EXACTLY 2 items. Values pure Devanagari Hindi me, English nahi. Pune = पुणे, 600 = ६०० likhna. Shabd \"सोसाइटी\" aaye, \"कभी\" na aaye.",
 "json_deva", "सोसाइटी", "कभी", ["पुणे", "६००"])
inst("municipal", ["fact_grounded", "numeric_script"],
 "Lucknow me birth certificate ki 3 copy leni hain, 50 rupay ek copy. Process par EXACTLY 3 numbered lines do. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. 50 = ५०, Lucknow = लखनऊ. \"दफ्तर\" shabd zaroor aaye, \"बहुत\" shabd nahi.",
 "numbered_lines", "दफ्तर", "बहुत", ["५०", "लखनऊ"])
inst("municipal", ["voice_note", "pure_script_output"],
 "colony me kachra nahi uth raha, complaint kaise karein? EXACTLY 3 bullet points me batao, total 15 se 65 shabd. Pure Devanagari, English ek bhi nahi. \"शिकायत\" shabd zaroor likhna, \"हमेशा\" nahi.",
 "bullets", "शिकायत", "हमेशा")
inst("municipal", ["roman_instruction", "json_strict"],
 "ped ki chhantai ke liye aavedan dena hai, kya dhyan rakhein? Sirf valid JSON do, koi markdown ya extra text nahi. Sirf do keys honi chahiye: title aur tips. tips me EXACTLY 2 items. Values pure Devanagari me, English nahi. Value me \"आवेदन\" shabd aana chahiye, \"अक्सर\" nahi.",
 "json_deva", "आवेदन", "अक्सर")
# services
inst("services", ["fact_grounded", "numeric_script"],
 "Noida me 3 AC ki service karani hai, 599 rupay ek AC. Is par EXACTLY 3 numbered lines do. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. 599 = ५९९, Noida = नोएडा. \"फिल्टर\" shabd aana chahiye, \"सबसे\" nahi.",
 "numbered_lines", "फिल्टर", "सबसे", ["५९९", "नोएडा"])
inst("services", ["fact_grounded", "mixed_script", "whatsapp_typo"],
 "plumber ka visit charge 350 rupay tha aur 5 tap washer lage. Customer ko message banana hai: EXACTLY 3 bullet points, total 15 se 65 shabd, pure Devanagari only. 350 = ३५०, 5 = ५ likhna. \"टोंटी\" shabd aaye, \"कभी\" shabd nahi.",
 "bullets", "टोंटी", "कभी", ["३५०", "५"])
inst("services", ["json_strict", "voice_note"],
 "ghar ki deep cleaning se pehle kya taiyari karein, sirf JSON me bata do (markdown nahi, extra text nahi). Keys exactly title, tips; tips me EXACTLY 2 items. JSON ki values pure Devanagari me, English nahi. Value me \"कमरा\" shabd zaroor ho, \"बहुत\" shabd nahi.",
 "json_deva", "कमरा", "बहुत")
inst("services", ["fact_grounded", "numeric_script"],
 "Kolkata me carpenter 2 din ke liye bulaya, 900 rupay per din. Is par EXACTLY 3 numbered lines likho. Har line ki shuruaat 1. 2. 3. se karo, isi order mein. Sirf line numbers ke liye English digits use karo. Baaki sab Devanagari mein likho. Har line mein number ke alawa kam se kam 4 shabd hon. Kolkata = कोलकाता, 900 = ९०० likhna. \"मिस्त्री\" word aana chahiye, \"हमेशा\" nahi.",
 "numbered_lines", "मिस्त्री", "हमेशा", ["कोलकाता", "९००"])

def build_inst():
    return [{"id": f"nat_inst_{i:03d}", "split": "natural60", "domain": c["domain"], "phenomena": c["ph"],
             "provenance": PROV, "messages": [{"role": "user", "content": c["prompt"]}], "rules": c["rules"]}
            for i, c in enumerate(I, 1)]

if __name__ == "__main__":
    for name, rows in (("natural60_state.jsonl", build_state()), ("natural60_inst.jsonl", build_inst())):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(name, len(rows))
