// Rift Breaker v5: the voyage. The Long Shot carries the seed vault to Landfall, the first colony on Proxima b.
// Between some clusters (about every third, and at every new stage) the crew meets something on the way and the
// player decides. Each choice shows its cost before it is taken. Choices are saved (rb.voy) and some come back later.
//
// Event fields: id, w (stages where it can happen, null = any), need ('event:choice' that must have been made),
// art (art/events/<art>.webp), who (crew face for the speaker line), t (title), p (one or two short lines),
// o (2-3 options: t label, fx effects, tag text when it costs nothing, note a short consequence shown with the costs,
// need 'flag:value' that keeps the option shut unless a story flag allows it, out the line shown after).
// key: a story event, picked before echoes and fillers so it is never crowded out.
// from (v5r19): the event waits until this cluster of its stage (0-9).
// fv (v5r24): per-flag overrides, e.g. { 'apple:0': { p, o } } swaps the prompt and options while that story flag is set.
// nfl (v5r14): story flags that keep an event away, e.g. { apple: 0 } (fires only while the apples are aboard).
// v (optional): per-stage overrides, e.g. { 4: { who, p } } swaps the speaker and prompt at stage 5.
// fx keys: mo months of food margin at Landfall (starts at `margin`, only time costs lower it), bit stargold, flag story flags (rb.voy.fl, e.g. { apple: 0 }), vault seed vault % (+/-), boon (v5r12: story choices never cost energy; costs are ship-side: vault, months, stargold), boon a help for the next cluster,
// risk { p, vault } a chance (p) of a vault loss, shown as a chance on the option (later: 1 shows it but a follow-up event rolls it;
// out can then be [line if spared, line if hit])
// (shield: one shield charge, core: one spare core, wide: wide skiff for 20 s, slow: slow core for 15 s).
window.RB_VOYAGE = {
  colony: 'Landfall',
  cargo: 'seed vault',
  // the vault: losing cores shakes the hold; core losses alone never take it below `floor` for new players
  // (before level `lateFrom`), and never below `floorLate` after that
  margin: 12,   // v5r9: months of food Landfall has to spare when the ark lands; slow choices spend it
  vault: { start: 100, lose: 3, clean: 1, floor: 40, floorLate: 20, lateFrom: 15, easy: 3 },
  boons: { shield: 'Shield charged', core: 'Spare core', wide: 'Wide skiff', slow: 'Slow core' },
  events: [
    { id: 'flare', w: [0, 4], art: 'flare', who: 'forge', t: 'Solar storm',
      p: 'Solar storm. The proton wave hits in twenty minutes.',
      v: { 4: { who: 'nyx', p: 'Proxima flare. Red dwarfs throw these daily. Proton wave in twenty minutes.' } },
      o: [{ t: 'Slow down behind the ore', fx: { mo: -1 }, out: 'We sheltered in the ore field’s shadow and lost a month.' },
          { t: 'Ride on the shield', fx: { vault: -8, boon: 'shield' }, out: 'The shield drank the storm and kept a charge. Eight trays didn’t.' }] },
    { id: 'probe', w: [0, 1, 2], art: 'probe', who: 'spark', t: 'A dead probe',
      p: 'Tumbling past. Its stamp is worn smooth.',
      o: [{ t: 'Strip it for parts', fx: { bit: 50 }, out: 'Fifty stargold of parts. The rest drifts on.' },
          { t: 'Copy its log', fx: {}, tag: 'Bo reads it later', icon: 'log', out: 'The log is locked with our own code. Bo will try to read it.' }] },
    { id: 'tug', w: [1], art: 'tug', who: 'quill', t: 'Adrift',
      p: 'A mining tug, engines cold. Mara and Teo wave. Air for a week.',
      o: [{ t: 'Tow them to the Belt station', fx: { mo: -1, flag: { tug: 0 } }, out: 'A month’s detour. Mara and Teo are safe at the station. They say they owe us one.' },
          { t: 'Call the station and fly on', fx: { flag: { tug: 1 } }, out: 'A rescue is three days out. They should make it. Quill marks the spot.' }] },
    { id: 'jupiter', w: [1, 2], art: 'jupiter', who: 'quill', t: 'Jupiter',
      p: 'We’re still slow, still on the laser. Jupiter could fling us faster. Its radiation would test the vault.',
      o: [{ t: 'Slingshot past Jupiter', fx: { mo: 1, vault: -5 }, out: 'Short lane through Jupiter’s radiation belts. A month saved. Five trays cooked in the radiation.' },
          { t: 'Take the long way', fx: { mo: -1 }, out: 'Wide of the belts. Slower: Landfall waits a month longer.' }] },
    { id: 'gully', w: [1, 3], art: 'gully', who: 'gully', t: 'Gully’s offer',
      p: '“Genuine cryo seal, pilot. Ten per cent colder or your stargold back. Ish.”',
      o: [{ t: 'Buy the seal', fx: { bit: -30, vault: 4 }, out: 'It’s fitted. Four warm trays are cold again. Bo is still reading the label.' },
          { t: 'No thanks, Gully', fx: {}, tag: 'Stargold kept', out: '“Your loss.” It usually isn’t. He writes something down.' }] },
    { id: 'breach', w: null, art: 'breach', who: 'bo', t: 'Hull breach',
      p: 'A grain of dust hit the hold at our speed. The outer wall is gone. The vault wall held, just.',
      o: [{ t: 'Patch it properly', fx: { mo: -1 }, out: 'A month of welding. The hold is tighter than it was at launch.' },
          { t: 'Seal that section off', fx: { vault: -4 }, out: 'Sealed. Four trays were on the wrong side of the door.' }] },
    { id: 'ice', w: [2, 3], art: 'ice', who: 'bo', t: 'Clean ice',
      p: 'A moonlet of clean ice. Our coolant could use it.',
      o: [{ t: 'Top up the coolant', fx: { mo: -1, vault: 6 }, out: 'A month alongside to melt it in. Six warm trays are cold again.' },
          { t: 'Mine it for stargold', fx: { bit: 40 }, out: 'Forty stargold of ice in the hold.' }] },
    { id: 'letter', w: [2, 3], art: 'letter', who: 'forge', t: 'A letter from Landfall',
      p: 'Ama writes again. Four years old, like all her letters. She asks if we carry apples. She has never seen one.',
      o: [{ t: 'Promise her apples', fx: { flag: { ama: 1 } }, tag: 'A promise to keep', out: 'Ten kinds of apple, all in tray 212. We promised her a tree by her window.' },
          { t: 'Tell her the truth', fx: { flag: { ama: 0 } }, tag: 'The truth', out: 'Apples, if the cold holds. She says she’ll wait.' }],
      // v5r24: after "Save the grain" (apple:0) the apples have thawed, so the letter can't promise tray 212
      fv: { 'apple:0': { p: 'Ama writes again. Four years old, like all her letters. She asks if we carry apples. Ours thawed when the pump died.',
        o: [{ t: 'Promise her apples anyway', fx: { flag: { ama: 1 } }, tag: 'A promise to keep', out: 'We promised her a tree. We have no seeds for one.' },
            { t: 'Tell her the truth', fx: { flag: { ama: 0 } }, tag: 'The truth', out: 'The apples thawed. She says she’ll wait anyway.' }] } } },
    { id: 'tidal', w: [4], art: 'tidal', who: 'rook', t: 'The dead star',
      p: 'A dead star of five suns’ mass. Our course bends round it either way.',
      o: [{ t: 'Burn wide of it', fx: { mo: -1 }, out: 'Wide and slow: Landfall waits a month longer, but the tides never touched the stern.' },
          { t: 'Skim close for speed', fx: { vault: -12, mo: 1 }, out: 'Twelve trays cracked in the stern. Landfall gets a month back.' }] },
    { id: 'silence', key: 1, w: [3], art: 'silence', who: 'rook', t: 'Earth’s last order',
      p: 'Earth’s last order: drop the duplicate trays for speed. Six hours old.',
      o: [{ t: 'Obey Earth', fx: { mo: 1, vault: -4, flag: { defy: 0 } }, out: 'Duplicates out, a month faster. Four trays had no twin after all.' },
          { t: 'Overrule them', fx: { mo: -1, flag: { defy: 1 } }, out: 'Every tray stays. Earth’s month goes with them. They’ll hear in six hours.' }] },
    // v5r17: Earth's answer comes in the Long Dark, six light hours out: six hours there, six back, so twelve hours of silence
    { id: 'defyback', key: 1, w: [3], need: 'silence:1', art: 'silence', who: 'forge', t: 'Earth’s answer',
      p: 'Your refusal reached us. The board let it stand. Good.',
      o: [{ t: 'Fly on', fx: {}, tag: 'The trays stay', out: 'Rook pins it to the hold door.' }] },
    { id: 'stowaway', w: [1], art: 'tug', who: 'rook', t: 'Stowaway',
      p: 'Heat in the hold. A kid from the Belt station, behind tray 40.',
      o: [{ t: 'Keep her', fx: { mo: -1 }, out: 'Her name is Kit. One more mouth to feed: Landfall waits a month longer.' },
          { t: 'Pod her home', fx: { bit: -30 }, out: 'Thirty stargold for the mail pod. Kit went home with a lecture and a ration bar.' }] },
    { id: 'thaw', w: [2], art: 'breach', who: 'bo', t: 'Power cut',
      p: 'A coolant pump died. I can save the grain or the fruit. Not both.',
      o: [{ t: 'Save the grain', fx: { vault: -5, flag: { apple: 0 } }, out: 'The grain is cold. Five fruit trays thawed, apples and all.' },
          { t: 'Save the fruit', fx: { vault: -8, flag: { apple: 1 } }, out: 'The orchards live. Eight grain trays are gone, and the first harvest will be thin.' }] },
    // v5r11: the crew's own food can go ahead to Landfall
    { id: 'rations', w: [2], art: 'letter', who: 'bo', t: 'Spare rations',
      p: 'The crew’s own food stores. Landfall needs them more.',
      o: [{ t: 'Save them for Landfall', fx: { mo: 1, vault: -3 }, out: 'The crew eats thin, and Landfall gets a month back. Tired hands, loose seals: three trays warmed.' },
          { t: 'Keep the crew fed', fx: { mo: -1, vault: 3 }, out: 'A fed crew keeps the seals tight: three trays colder. Landfall waits a month longer.' }] },
    { id: 'mayday', w: [3], art: 'probe', who: 'nyx', t: 'Mayday',
      p: 'A pod from Landfall’s first ark, pinging for sixty years. Seeds inside, half dead. Maybe blighted.',
      o: [{ t: 'Merge them into our vault', fx: { vault: 8, bit: -40, risk: { p: .3, vault: -10 }, flag: { mayday: 1 } }, out: ['Forty stargold of sorting gear. Bo sorted the living from the dead. Eight trays of kinds we never had, and no blight.', 'Forty stargold of sorting gear. Eight trays of new kinds, and a blight that took ten of ours with it.'] },
          { t: 'Leave it', fx: {}, tag: 'We fly on', out: 'It pings behind us for an hour, then stops.' }] },
    { id: 'quarantine', w: [2, 3], art: 'breach', who: 'bo', t: 'Mould',
      p: 'A seal failed on tray 88. It’s warming. Damp gets in, mould follows.',
      o: [{ t: 'Burn tray 88', fx: { vault: -3 }, out: 'Tray 88 and the two beside it are gone. The rest stay clean.' },
          { t: 'Isolate and hope', fx: { risk: { p: .5, vault: -6, later: 1 } }, out: 'I boxed tray 88. We’ll know in a week.' }] },
    // v5r19: at stage 5, late (from its 7th cluster): a year from landing
    { id: 'eats', key: 1, w: [4], from: 6, art: 'letter', who: 'nyx', t: 'Who eats first',
      p: 'A full harvest takes eight months. Fast crops now, or the slow staples they’ll need for decades?',
      o: [{ t: 'Wake the fast greens', fx: { mo: 1, vault: -4, flag: { greens: 1 } }, out: 'They’ll eat by spring, and the stores last a month longer. Four trays of wheat seed went into greens.' },
          { t: 'Keep the staples cold', fx: { flag: { greens: 0 } }, out: 'The wheat stays cold. Bread for a century.' }] },
    // v5r14: by the hole: only while tray 212 (the apples) is still aboard (not thawed, not promised to the ring)
    { id: 'horizon', key: 1, w: [4], nfl: { apple: 0, price: 1 }, art: 'tidal', who: 'bo', t: 'Tray 212',
      p: 'Tray 212 tore loose. It’s falling towards the hole.',
      o: [{ t: 'Chase it', fx: { mo: -1 }, out: 'Caught at the edge. Our clocks say an hour. Landfall’s say a month.' },
          { t: 'Let it fall', fx: { vault: -1, flag: { apple: 0, t212: 'hole' } }, out: 'The apples fell forever. We’ll have to tell Ama ourselves.' }] },
    { id: 'price', key: 1, w: [4], art: 'letter', who: 'hush', t: 'The signal’s price',
      p: 'The first Spark asks for one tray. The best one. “Proof we came.”',
      o: [{ t: 'Give it tray 212', fx: { vault: -1, mo: 1, flag: { price: 1, apple: 0 } }, need: 'apple:1', out: 'Tray 212 stays in the ring’s cold hold. In return, a short lane: a month back for Landfall.' },
          { t: 'Every tray goes to Landfall', fx: { flag: { price: 0 } }, out: 'Every tray stays aboard for Landfall.' }] },
    { id: 'sail', key: 1, w: [4], art: 'tidal', who: 'nyx', t: 'The first sail',
      p: 'The first Spark’s sail, forty years in orbit round the hole. Its memory still pings.',
      o: [{ t: 'Go in and grab it', fx: { vault: -6, flag: { sail: 1 } }, out: 'The tides took six trays. The old memory is aboard, cold but whole.' },
          { t: 'Leave it circling', fx: {}, tag: 'It stays in orbit', out: 'It will circle there longer than the Sun will shine.' }] },
    // v5r10: the margin moves both ways: Earth's launch laser can buy a month back, at a cost to the vault
    { id: 'beam', key: 1, w: [3], art: 'flare', who: 'rook', t: 'Last push',
      p: 'Earth’s launch laser can reach us one last time. Spread the sail, and the shield comes down.',
      o: [{ t: 'Catch the push', fx: { mo: 1, vault: -5 }, out: 'A month back for Landfall. Dust got through while the sail was out. Five trays lost.' },
          { t: 'Keep the shield up', fx: {}, tag: 'The shield stays up', out: 'The beam fades behind us.' }] },
    // echoes: earlier choices come back
    { id: 'tray88', key: 1, w: [2, 3, 4], need: 'quarantine:1', art: 'breach', who: 'bo', t: 'Tray 88',
      p: 'Time to open tray 88’s box.',
      o: [{ t: 'Open the box', fx: { risk: { p: .5, vault: -6 } }, out: ['The mould died. Tray 88 lives, and so does its barley.', 'It spread. Six trays gone.'] }] },
    { id: 'kit', key: 1, w: [4], need: 'stowaway:0', art: 'tug', who: 'rook', t: 'Kit’s request',
      p: 'Kit asks to hold one tray when we land.',
      o: [{ t: 'Give her the apples', fx: { flag: { kit: 'apples' } }, need: 'apple:1,price:0', tag: 'Tray 212', out: 'Kit hugs tray 212 like it might hatch.' },
          { t: 'Give her the wheat', fx: { flag: { kit: 'wheat' } }, tag: 'The first loaf', out: 'Kit takes the wheat. She says the first loaf is hers.' }] },
    { id: 'stowseal', w: [2, 3, 4], need: 'stowaway:0', art: 'breach', who: 'bo', t: 'Kit',
      p: 'Seal burns on my hands. Kit finished the vault door for me. Small hands, she says.',
      o: [{ t: 'Give her a crew badge', fx: { vault: 6 }, out: 'Her seal holds six trays cold. Kit wears the badge on her sleeve. Rook pretends he made it.' }] },
    { id: 'probelog', w: [3, 4], need: 'probe:1', art: 'probe', who: 'bo', t: 'The probe’s log',
      p: 'The log is from the first Long Shot, forty years ago. It maps every safe lane to Proxima.',
      o: [{ t: 'Load the safe lanes', fx: { mo: 1, boon: 'slow' }, out: 'Shorter lanes, calmer rocks: a month back for Landfall. Thank you, first Spark.' },
          { t: 'Sell the original to Earth', fx: { bit: 75 }, out: 'Earth’s bounty pays for the original. Quill kept a sketch.' }] },
    // v5r13: the skim bent the stern frame (the tides that slowed the clocks pulled harder on the stern)
    { id: 'slip', key: 1, w: [4], need: 'tidal:1', art: 'tidal', who: 'rook', t: 'The stern frame',
      p: 'Our clocks lost four seconds by the hole. The stern frame lost more.',
      o: [{ t: 'Brace it with tray racks', fx: { vault: -3 }, out: 'Bo gave up three trays to brace the frame. It holds.' },
          { t: 'Fly it bent', fx: { risk: { p: .3, vault: -8 } }, out: ['It creaked all the way out. It held.', 'The frame gave on the next burn. Eight trays went with it.'] }] },
    { id: 'tugback', w: [2, 3], need: 'tug:0', art: 'tug', who: 'quill', t: 'Old friends',
      p: 'Mara and Teo found a crate of spare parts and fired it after us.',
      o: [{ t: 'Catch the crate', fx: { bit: 80 }, out: 'Eighty stargold of spare parts. Written on the lid: “Fly safe. Plant something for us.”' }] },
    // v5r14: saying no to Gully is a real choice: he comes back with a cheaper, honest deal
    { id: 'gullyback', w: [2, 3, 4], need: 'gully:1', art: 'gully', who: 'gully', t: 'Gully again',
      p: '“Last offer, pilot. Half price, real gasket, I fit it myself.”',
      o: [{ t: 'Buy it now', fx: { bit: -15, vault: 4 }, out: 'Gully fitted it in an hour: four trays colder. Bo checked it twice. It’s real.' },
          { t: 'Still no', fx: {}, tag: 'Stargold kept', out: '“You’re learning,” he says, and means it.' }] },
    { id: 'seal', w: [2, 3, 4], need: 'gully:0', art: 'gully', who: 'bo', t: 'The cryo seal',
      p: 'I finished the label. The seal is slag. There’s a real spare gasket in the box.',
      o: [{ t: 'Fit the spare', fx: { vault: 2 }, out: 'A good gasket: two more trays colder. The seal is in the bin.' }] }
  ],
  // the vault is set up in the first scene (w0_in), so there is no separate cargo scene
};
