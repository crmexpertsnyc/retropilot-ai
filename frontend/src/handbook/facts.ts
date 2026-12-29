/** The handbook: written for RetroPilot. Numbers that sources disagree about are given as a range or left out. */
export interface Row { name: string; text: string; code?: string }

export const HISTORY: Row[] = [
  { name: '1981', text: 'MOS Technology, Commodore\'s own chip company, designs new chips for picture and sound: the VIC-II and the SID.' },
  { name: 'January 1982', text: 'Commodore shows the C64 at the Consumer Electronics Show in Las Vegas.' },
  { name: 'August 1982', text: 'It goes on sale in the United States for 595 dollars. The 1541 disk drive follows.' },
  { name: '1983', text: 'A price war. The C64 costs a fraction of its first price and is sold in toy shops and department stores.' },
  { name: '1984', text: 'The SX-64 comes out: a C64 with a disk drive and a small colour screen in one case that you can carry.' },
  { name: '1985', text: 'The Commodore 128 comes out. It has a C64 inside: hold the C= key while switching on, or type GO64.' },
  { name: '1986', text: 'The C64 gets a flatter, lighter case (the C64C). GEOS gives it windows, icons and a mouse pointer.' },
  { name: 'Late 1980s', text: 'The demo scene grows. Groups make the C64 do things its designers said it could not, such as showing pictures in the border.' },
  { name: '1990', text: 'The C64GS, a C64 without a keyboard for cartridges only, does badly.' },
  { name: 'April 1994', text: 'Commodore closes. Estimates of how many C64s were sold run from about 12.5 to 17 million.' },
  { name: '2000s and after', text: 'Emulators, new disk drives and programmable chips keep it going. New games, demos and music come out every week.' },
  { name: '2025', text: 'A new Commodore company announces the Commodore 64 Ultimate, which rebuilds the machine in a programmable chip.' },
]
export const INSIDE: Row[] = [
  { name: 'Processor', text: 'MOS 6510, close to 1 MHz: 1.023 MHz in America (NTSC), 0.985 MHz in Europe (PAL).' },
  { name: 'Memory', text: '64 KB. After switching on, 38,911 bytes are free for BASIC. Machine code can use nearly all of it.' },
  { name: 'Picture', text: 'VIC-II: 320 by 200 dots, 16 fixed colours, 40 by 25 letters.' },
  { name: 'Sprites', text: 'Eight at a time, 24 by 21 dots each. By moving them while the picture is drawn, games show many more.' },
  { name: 'Sound', text: 'SID: three voices, four wave shapes, a filter. Designed by Bob Yannes, who later co-founded the synthesizer company Ensoniq.' },
  { name: 'Joysticks', text: 'Two ports. Many games want port 2, because port 1 shares its lines with the keyboard and can type by accident.' },
  { name: 'PAL and NTSC', text: 'A PAL C64 draws 50 pictures a second, NTSC about 60. So music made for one plays at another speed on the other.' },
]
export const BASIC: Row[] = [
  { name: 'LOAD"$",8', text: 'Loads the list of files on the disk. Then type LIST. It replaces the program in memory.' },
  { name: 'LOAD"NAME",8', text: 'Loads a BASIC program from disk drive 8.' },
  { name: 'LOAD"*",8,1', text: 'Loads the first program on the disk to the place it was saved from. This starts most games.' },
  { name: 'RUN', text: 'Starts the program. RUN 100 starts at line 100.' },
  { name: 'LIST', text: 'Shows the program. LIST 10-50 shows a part. Hold CTRL to slow it down.' },
  { name: 'NEW', text: 'Clears the program in memory.' },
  { name: 'SAVE"NAME",8', text: 'Saves your program to disk.' },
  { name: 'VERIFY"NAME",8', text: 'Checks the program on disk against the one in memory.' },
  { name: 'PRINT', text: 'Shows text or a result. ? is short for it.', code: '10 PRINT "HELLO"\n20 PRINT 6*7' },
  { name: 'INPUT', text: 'Asks for something and keeps the answer.', code: '10 INPUT "YOUR NAME";N$\n20 PRINT "HI ";N$' },
  { name: 'GET', text: 'Reads one key without waiting.', code: '10 GET K$:IF K$="" THEN 10\n20 PRINT "YOU PRESSED ";K$' },
  { name: 'FOR and NEXT', text: 'Repeats lines a number of times.', code: '10 FOR I=1 TO 10\n20 PRINT I\n30 NEXT I' },
  { name: 'IF and THEN', text: 'Does something only when it is true. There is no ELSE.', code: '10 X=INT(RND(1)*6)+1\n20 IF X=6 THEN PRINT "SIX!"' },
  { name: 'GOTO', text: 'Goes on at another line.' },
  { name: 'GOSUB and RETURN', text: 'Goes to another line and comes back.' },
  { name: 'READ and DATA', text: 'Keeps numbers and words inside the program.', code: '10 FOR I=1 TO 3:READ A:PRINT A:NEXT\n20 DATA 5,10,15' },
  { name: 'POKE', text: 'Puts a number from 0 to 255 into a place in memory.', code: 'POKE 53280,0' },
  { name: 'PEEK', text: 'Reads a place in memory.', code: 'PRINT PEEK(53280) AND 15' },
  { name: 'RND(1)', text: 'A random number from 0 up to, but not including, 1.' },
  { name: 'CHR$', text: 'A letter from its number. PRINT CHR$(147) clears the screen.' },
  { name: 'SYS', text: 'Starts machine code. SYS 64738 restarts the computer.' },
]
export const POKES: Row[] = [
  { name: 'POKE 53280,n', text: 'Colour of the border, 0 to 15.' },
  { name: 'POKE 53281,n', text: 'Colour of the background, 0 to 15.' },
  { name: 'POKE 646,n', text: 'Colour of the text you type next, 0 to 15.' },
  { name: 'POKE 650,128', text: 'All keys repeat while you hold them. POKE 650,0 puts it back.' },
  { name: 'POKE 54296,15', text: 'Sound on full volume. 0 is silent.' },
  { name: 'PRINT CHR$(14)', text: 'Upper and lower case letters. CHR$(142) goes back to capitals and pictures.' },
  { name: 'PRINT PEEK(56320)', text: 'Reads the joystick in port 2. 127 means nothing is pressed. Port 1 is 56321.' },
  { name: 'PRINT PEEK(197)', text: 'The key held down now. 64 means none.' },
  { name: 'SYS 64738', text: 'Restarts the C64, as if you switched it off and on.' },
  { name: '10 PRINT CHR$(205.5+RND(1));:GOTO 10', text: 'The famous one-line maze. Try it in the toy box.' },
]
export const KEYS: Row[] = [
  { name: 'RUN/STOP', text: 'Stops a BASIC program. CONT goes on with it.' },
  { name: 'RUN/STOP + RESTORE', text: 'Puts the screen and colours back. Your BASIC program stays in memory. Hit RESTORE firmly.' },
  { name: 'SHIFT + RUN/STOP', text: 'Loads and starts the next program from tape.' },
  { name: 'SHIFT + CLR/HOME', text: 'Clears the screen. Without SHIFT the cursor goes to the top left.' },
  { name: 'C= + SHIFT', text: 'Switches between capitals with pictures, and upper and lower case.' },
  { name: 'CTRL + 1 to 8', text: 'Text colour: black, white, red, cyan, purple, green, blue, yellow.' },
  { name: 'C= + 1 to 8', text: 'Text colour: orange, brown, light red, dark grey, grey, light green, light blue, light grey.' },
  { name: 'CTRL + 9 and CTRL + 0', text: 'Reverse letters on and off.' },
  { name: 'INST/DEL', text: 'Deletes the letter before the cursor. With SHIFT it makes room for one.' },
]
export const FILES: Row[] = [
  { name: 'D64', text: 'A 1541 disk, one side: 683 blocks, of which 664 are free on an empty disk. The usual format.' },
  { name: 'D71 and D81', text: 'Disks of the two-sided 1571 (1,328 blocks free) and the 3.5-inch 1581 (3,160 blocks free).' },
  { name: 'G64', text: 'A 1541 disk with its raw tracks. Needed for some copy-protected originals.' },
  { name: 'PRG', text: 'One program. Its first two bytes tell where in memory it goes.' },
  { name: 'CRT', text: 'A cartridge. Starts at once.' },
  { name: 'TAP and T64', text: 'Tapes: TAP is the sound pattern of a real tape, T64 is a box of programs made for emulators.' },
  { name: 'SID', text: 'Music from a game or demo, with the code that plays it.' },
]
export const WORDS: Row[] = [
  { name: 'Block', text: '256 bytes on a disk, 254 of them for your data. Directories count in blocks.' },
  { name: 'Border', text: 'The coloured frame around the picture. Normal programs cannot draw in it; demos do.' },
  { name: 'Cracktro', text: 'A small intro a group put in front of a game it had copied. The demo scene grew out of them.' },
  { name: 'Fast loader', text: 'A program that makes the slow 1541 load several times faster.' },
  { name: 'Kernal', text: 'The part of the C64\'s built-in software for keyboard, screen and disk. Yes, with an a.' },
  { name: 'PETSCII', text: 'Commodore\'s set of letters and small pictures. The pictures are on the front of the keys.' },
  { name: 'Raster', text: 'The beam that draws the picture line by line. Changing colours in time with it gives the famous bars.' },
  { name: 'SID', text: 'The sound chip, and the files with its music.' },
  { name: 'Type-in', text: 'A program printed in a magazine for you to type in. One wrong number and it does not work.' },
]

export interface Question { ask: string; answers: string[]; why: string }
/** The first answer is the right one; the page shuffles them. */
export const QUESTIONS: Question[] = [
  { ask: 'How many voices does the C64\'s sound chip have?', answers: ['Three', 'Two', 'Four', 'Eight'], why: 'The SID has three. Composers switch between notes very fast to make them sound like more.' },
  { ask: 'What does POKE 53280,0 do?', answers: ['Makes the border black', 'Restarts the C64', 'Turns the sound off', 'Clears the screen'], why: '53280 is the border and 0 is black. 53281 is the background.' },
  { ask: 'How many bytes are free for BASIC after switching on?', answers: ['38,911', '64,000', '65,536', '16,384'], why: 'The start screen says so. The rest is hidden behind the built-in software or used by the screen.' },
  { ask: 'Which key helps you to slow down a LIST?', answers: ['CTRL', 'RESTORE', 'F1', 'CLR/HOME'], why: 'Hold CTRL and the lines come slowly. RUN/STOP stops the list.' },
  { ask: 'How many hardware sprites can the VIC-II show at one time?', answers: ['Eight', 'Four', 'Sixteen', 'Thirty-two'], why: 'Eight at a time. Games show more by using them again further down the screen.' },
  { ask: 'In which city was the C64 shown for the first time?', answers: ['Las Vegas', 'New York', 'London', 'Hanover'], why: 'At the Consumer Electronics Show in January 1982.' },
  { ask: 'What does LOAD"$",8 load?', answers: ['The list of files on the disk', 'The newest program', 'The high scores', 'A program called Dollar'], why: 'Then LIST shows it. Careful: it replaces the program in memory.' },
  { ask: 'How many blocks are free on an empty D64 disk?', answers: ['664', '683', '360', '1,000'], why: 'The disk has 683 blocks, but the directory track is kept for the list of files.' },
  { ask: 'What is the C64\'s processor?', answers: ['6510', 'Z80', '68000', '8088'], why: 'The 6510 is close to the 6502 of the Apple II, with a few extra lines to switch memory.' },
  { ask: 'Which joystick port do many games use?', answers: ['Port 2', 'Port 1', 'Both at once', 'The user port'], why: 'Port 1 shares its lines with the keyboard, so moving the stick there can type letters.' },
  { ask: 'What is a type-in?', answers: ['A program printed in a magazine', 'A kind of keyboard', 'A typing error', 'A password'], why: 'You typed the listing in yourself, line by line.' },
  { ask: 'How many colours does the C64 have?', answers: ['16', '8', '64', '256'], why: 'Sixteen fixed colours, from black to light grey.' },
  { ask: 'What was special about the SX-64?', answers: ['You could carry it', 'It had no keyboard', 'It had 128 KB', 'It ran on batteries'], why: 'Screen, drive and computer in one case with a handle. It still needed a wall socket.' },
  { ask: 'What does SYS 64738 do?', answers: ['Restarts the C64', 'Shows all sprites', 'Formats the disk', 'Starts the monitor'], why: 'It jumps to the code that runs when you switch on.' },
  { ask: 'How do you go to C64 mode on a Commodore 128?', answers: ['Type GO64', 'Type RUN64', 'Press F8', 'Load it from disk'], why: 'Or hold the C= key while switching it on.' },
  { ask: 'Who designed the SID chip?', answers: ['Bob Yannes', 'Jack Tramiel', 'Rob Hubbard', 'Steve Wozniak'], why: 'Later he co-founded the synthesizer company Ensoniq. Rob Hubbard is one of its best-known composers.' },
  { ask: 'What is PETSCII?', answers: ['Commodore\'s letters and small pictures', 'A game for kids', 'A disk format', 'A printer'], why: 'The name comes from the PET, Commodore\'s first computer.' },
  { ask: 'Why does a European game often run faster on an American C64?', answers: ['It draws about 60 pictures a second, not 50', 'It has more memory', 'The disk turns faster', 'The keyboard is different'], why: 'Many games move once per picture, so more pictures a second means more speed.' },
  { ask: 'How large is a sprite?', answers: ['24 by 21 dots', '16 by 16 dots', '8 by 8 dots', '32 by 32 dots'], why: 'That fits into 63 bytes. It can be shown twice as wide or tall.' },
  { ask: 'What do RUN/STOP and RESTORE do together?', answers: ['Put the screen and colours back', 'Erase the program', 'Load from tape', 'Lock the keyboard'], why: 'Your BASIC program stays in memory, so you can LIST it again.' },
]
/** The same question all day, another one tomorrow. */
export const questionOf = (day: number): Question => QUESTIONS[((day * 7) % QUESTIONS.length + QUESTIONS.length) % QUESTIONS.length]
/** Answers in an order that depends on the question, so the right one isn't always first. */
export function shuffled(q: Question, seed: number): string[] {
  const list = [...q.answers]
  let n = seed + q.ask.length * 31
  for (let i = list.length - 1; i > 0; i--) { n = (n * 16807 + 11) % 2147483647; const j = n % (i + 1); [list[i], list[j]] = [list[j], list[i]] }
  return list
}
