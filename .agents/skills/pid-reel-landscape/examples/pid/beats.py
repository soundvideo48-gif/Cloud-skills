# Example beats.py: the PID sermon clip ("Our confidence does not rest on the smoothness of the road ...").
# Word indices refer to that video's transcript.json; copy the patterns, not the numbers.
# B1 "Our confidence does not rest on the smoothness of the road."
sfx("01_open_riser", 0, "whoosh")
serif_line([0, 1, 2, 3, 4, 5, 6], 70, f(11) - 1)
smx, smb = (round((LW - cw("smoothness", 150, .81)) / 2, 1), 250) if PORTRAIT else (CX, 240)
sm = [smx - 5, smb - 112, round(cw("smoothness", 150, .81) + 10, 1), 118]
L.append({"type": "words", "from": f(7) - 2, "to": f(11) - 1, "font": "cond", "size": 150, "sx": 0.81, "sy": 0.94, "x": smx, "base": smb, "lead": 0,
          "words": [{"w": "smoothness", "f": f(7), "box": sm, "boxf": [f(7) - 2, f(7) - 1], "until": f(11) - 1, "invert": {"frames": [f(7) + 2], "rect": sm}}]})
sfx("02_silhouette_hit_a", f(7) - 2)
serif_line([8, 9, 10], Y(300, 310), f(11) - 1)
# B2 "It rests on the character of the one writing the story of your life."
cond([[11, 12], [13, 14]], f(15) - 3)
payload_box(15, f(16) - 1)
cond([[16, 17, 18], [19]], f(20) - 1)
cond([[20, 21], [22, 23, 24]], f(25) - 1)
# B3 "God is not only the author, is the finisher, is the alpha and the omega."
cond([[25, 26], [27, 28, 29]], f(30) - 1)
behind(30, f(33) - 1, size=280)
behind(33, f(36) - 2, size=250)
negative([f(36) - 1])
shirt(36, f(39) - 2)
negative([f(39) - 1])
shirt(39, f(40) - 1)
# B4 "But don't just focus on the beginning and the end. What of what is in between?"
serif_line([40, 41, 42, 43], Y(250, 70), f(50) - 2, size=36, boxes="orange")
serif_line([44, 45, 46, 47, 48, 49], Y(300, 115), f(50) - 2, size=36, boxes="orange")
for i in (46, 49): sfx("08_panel_tick", f(i) - 2, "tick")
blockwipe(f(50) + 1)
serif_line([50, 51, 52, 53], Y(300, 115), f(56) - 1, size=36, boxes=None)
serif_line([54, 55], Y(345, 160), f(56) - 1, size=36, boxes=None)
# B5 "There is something in between. There is a process."
cond([[56, 57], [58]], f(59) - 1)
cond([[59, 60]], f(61) - 1)
cond([[61, 62, 63]], f(64) - 3)
payload_box(64, f(65) - 1, size=170)
# B6 "God is not only interested in the beginning and the end. He's also interested in the process."
cond([[65, 66], [67, 68]], f(69) - 1)
cond([[69], [70, 71]], f(72) - 1)
cond([[72], [73, 74, 75]], f(76) - 1)
burn(f(76) - 3)
cond([[76, 77], [78]], f(79) - 1)
cond([[79, 80], [81]], f(82) - 1)
# B7 "And rarely do you see anyone's life that moves in a straight line from promise to fulfillment."
serif_line([82, 83, 84, 85, 86, 87, 88], 70, f(95) - 1)
serif_line([89, 90, 91, 92], 115, f(95) - 1)
behind(93, f(95) - 1, size=200, word="straight line", clip="20_aerial_hit")
cond([[95, 96], [97, 98]], f(99) - 1)
# B8 "There are usually twists and turns. Sometimes you're frustrated."
cond([[99, 100], [101]], f(102) - 3)
payload_box(102, f(103) - 1, size=170)
negative([f(102) + 7, f(102) + 9, f(102) + 11])
cond([[103, 104]], f(105) - 1)
cond([[105], [106, 107]], f(108) - 1)
flashcut(f(107))
# B9 "Indeed, if you look at most of the people in scriptures, God moves in a circuitous way."
serif_line([108, 109, 110, 111, 112, 113, 114], 70, f(119) - 1, boxes="orange")
serif_line([115, 116, 117, 118], 115, f(119) - 1, boxes="orange")
sfx("08_panel_tick", f(116) - 2, "tick")
cond([[119, 120], [121, 122]], f(123) - 1)
negative([f(123) - 1])
shirt(123, f(124) + 10)
cond([[124]], f(125) - 1)
# B10 "And we know that the author is the one who is writing the story of your life, and is the one that will have to finish it and write how it will end."
cond([[125, 126, 127], [128, 129]], f(130) - 3)
payload_box(130, f(131) - 1, size=170)
cond([[131, 132, 133], [134, 135, 136]], f(137) - 1)
cond([[137, 138], [139, 140, 141]], f(142) - 1)
cond([[142, 143, 144, 145], [146, 147, 148]], f(149) - 1)
burn(f(150) - 3)
cond([[149, 150, 151]], f(152) - 1)
cond([[152, 153], [154, 155, 156, 157]], f(158) - 1)
# B11 "And I prophesy into your life of this year, this month [is end] gloriously for every one of us in Jesus' mighty name."
serif_line([158, 159, 160, 161, 162, 163], 70, f(171) - 1)
cond([[164, 165, 166], [167, 168]], f(171) - 1)
burn(f(171) - 3)
behind(171, f(172) + 6, size=230)
cond([[172, 173, 174], [175, 176]], f(177) - 1)
cond([[177, 178], [179, 180]], FOOT - 1)

# B-roll
# each B-roll beat holds about 4-5 s; the speaker stays on screen for the behind-the-head words and the shirt words
photo("road_0", f(7), f(20) - 1, dim=0.5, flash=[f(7)], zoom=[1.0, 1.12])                          # "smoothness of the road ... the one writing"
photo("sunrise_2", f(40), f(49) - 1, "framed", clip="20_aerial_hit", frame=FR_B)   # "But don't just focus on the beginning"
photo("sunset_1", f(49), f(50), "framed", clip=None, frame=FR_B)                  # "end." (block wipe reveals him)
photo("quill_0", f(76), f(82) - 1, "framed", clip="20_aerial_hit", frame=FR_A, zoom=[1.3, 1.4])  # "He's also interested in the process"
photo("straightroad_0", f(95), f(103) - 1, dim=0.7, flash=[f(95)], zoom=[1.0, 1.12])               # "from promise to fulfillment ... twists"
photo("winding_1", f(103), f(108) - 1, dim=0.75, flash=[f(103)], zoom=[1.0, 1.1])                  # "and turns. Sometimes you're frustrated."
photo("scripture_0", f(108), f(123) - 1, "collage", clip="08_panel_tick", items=[                   # "Indeed ... people in scriptures, God moves in a"
    {"img": "broll/scripture_0.jpg", "rect": COL[0], "rot": -3, "f": f(108)},
    {"img": "broll/scripture_3.jpg", "rect": COL[1], "rot": 4, "f": f(116)},
    {"img": "broll/scripture_1.jpg", "rect": COL[2], "rot": -6, "f": f(118)}])
sfx("08_panel_tick", f(116)); sfx("08_panel_tick", f(118))
photo("maze_1", f(124) + 11, f(136) - 1, dim=0.75, flash=[f(124) + 11], zoom=[1.0, 1.08])          # "And we know that the author is the one who is"
photo("typewriter_3", f(136), f(150) - 4, "torn", clip="09_myself_hit", dim=0.8, zoom=Y([1.0, 1.1], [1.45, 1.55]))  # "writing the story of your life ... will have to"
photo("finish_0", f(150), f(158) - 1, dim=0.7, zoom=[1.0, 1.1])                                    # "finish it and write how it will end." (burn leads in)
photo("calendar_1", f(158), f(171) - 5, "framed", clip="20_aerial_hit", frame=FR_C) # "And I prophesy ... this year, this month"
photo("sunburst_2", f(172) + 7, FOOT - 1, dim=0.75, flash=[f(172) + 7], zoom=[1.0, 1.1])           # "for every one of us ... mighty name."
