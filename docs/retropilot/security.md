# Security assessment

| Risk | Now | Left over |
|---|---|---|
| Generated source runs commands on the computer | Not possible: the assembler is a function inside the app | |
| A model's answer brings in something unwanted | Only known fields, with limits; texts are reduced to the C64's letters | Offensive or protected titles: a person checks the name |
| Text is sent to a cloud service unasked | Off by default, refused before the call; offline mode stops it for the whole app (`app/net.py`) | A local AI program may go online by itself |
| Costs run away | Limit per game, limit per call, one model call for each click; unknown prices are refused | Prices are estimates from a list |
| Agents call each other forever | Refused in code; stop switch for all; damaged switch means stopped | A thread that is computing ends by itself, not at once |
| Path tricks in file names | Fixed names and patterns; ids are checked | |
| A build is changed after its tests | Checksums are compared before each use | A person with access to the disk can change both |
| Release without a person | Gates in the server, not only on the page; MCP can only read | The `X-C64-Source` header is honesty, not proof. Approving a release and a name also needs this computer or the password |
| The emulator process | Own process, time limit, few environment variables, answers only on this computer | Chromium runs code from the bundled core |
| Device control reachable from the internet | Unchanged: home network only | Never open the port to the internet; set a password |
| Uploads by strangers, customers' data | Do not exist | A marketplace needs scanning, separation and moderation first |

Without a password, everybody on the home network can make, change and build games. That is how the rest of the app works too.
There is no button to delete a game; its folder is in `DATA_DIR/gamestudio`.
