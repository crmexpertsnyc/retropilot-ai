# CRM: The Game, the plan

"Customer Relationship Management", a RetroPilot Games production, presented by CRM Experts Online.
*Close deals. Keep customers happy. Survive the quarter.*

This is the owner's idea of 2026-12-28, put in order. **Built** is in the engine `service-lanes` and can be played. All else is planned.

## What it is

An arcade game about running a business. The player stands on the left; customers come from the right in four lanes: Sales, Support,
Success and Billing. Send a service package down the right lane, then be there when the contract comes back. It should be understood in 15
seconds, last 3 to 10 minutes, and never be won by just pressing fire. Everything in it is original: no art, music, names or code of other games.

## Stages

A stage starts when a person has played the one before it and found it fun.

| Stage | Content | State |
|---|---|---|
| 1 | Four lanes; New Lead, Angry and VIP; contracts, combos, lives, satisfaction; three levels; report; ranks; title screen; logo | **Built**, waits for a playtest |
| 2 | More customers, hazards, power-ups, eight levels with their own backgrounds, extra life rules | Eight levels, the Enterprise customer (wants two things), the five customers below, five power-ups, eight hazards and a backdrop for each level are **built** |
| 3 | Boss "The Broken CRM", bonus rounds, endless mode, demonstration on the title screen, instructions | **Built** (0.32.0), waits for a playtest |
| 4 | Web edition: touch, share card made on the device, installable | **Built** (0.32.0) for every C64 game of the studio; waits for a try on a real phone |
| 5 | Online scores and challenges; store pages; marketing | Planned; needs accounts, costs and approval |

## Customers

| Customer | Behavior | State |
|---|---|---|
| New Lead | Slow, one package | Built |
| Angry | Fast | Built |
| Enterprise | Wants two packages, worth more | Built |
| VIP | Rare, in a hurry, big reward | Built |
| Prospect | Fast; turns round before the counter when nothing is on its way to it. That costs no life | Built |
| Loyal | Comes back once with a renewal | Built |
| Ghost | Can't be seen on every other part of the way, but can be served | Built |
| Creeper | Slow, wants three packages | Built |
| Dodger | Gives nothing when served; the contract comes from the door when it leaves | Built |

## Hazards

Each one is announced with its name and a sound 3.6 seconds before it strikes. Only one is there at a time, and never together with a power-up.

| Hazard | In the game | State |
|---|---|---|
| Cloud Crash | One counter goes dark and stands still for 6 seconds | Built |
| Data Goblin | Packages fly at half speed for 8 seconds | Built |
| Economic Recession | Everybody hurries for 6 seconds and brings half the cash | Built |
| Spreadsheet Monster | Two more customers come | Built |
| Competitor | The customer farthest away goes elsewhere, if nothing flies to that counter. Costs no life | Built |
| Scope Creep | Every customer still far away wants one package more, up to three | Built |
| API Failure | Contracts stand still for 4 seconds, then all go on | Built |
| Churn Zombie | For 8 seconds, who leaves comes in again and has to be served again | Built |

## The boss: The Broken CRM (built)

It waits in the last level, Internet Apocalypse, moves from counter to counter and takes 16 packages. Customers keep coming until it is beaten, and
hazards strike as in the other levels. The CRM Experts Online power-up repairs a part of it: one hit. Beating it gives 10,000 points. Each time it goes
to another counter it leaves a problem at the old one, in turn (since 0.40.0): **Duplicate Record**, one more of a customer who is there; **Corrupted
Data**, all who come turn into another kind; **Unpaid Invoice**, a contract that has to be caught.

## Power-ups (built)

Bonuses, never advertisements: one drifts down a lane now and then, catching it is optional, and missing it costs nothing. Each has its
own symbol, sound and color, a name while it works, and a line on the page that takes turns with the title. The symbols are RetroPilot's
own drawings, not the logos of the products.

| Name | The idea | In the game |
|---|---|---|
| CRMCoPilot.AI, Revenue Intelligence | Bonus sales | All points count twice for 10 seconds |
| EngageProCRM.AI, Automated Follow-Up | Less impatience | Everybody walks slowly for 10 seconds |
| CRM Experts Online, Emergency CRM Rescue | Satisfaction comes back | 100 % satisfaction, and everybody steps back |
| ElevAIT IQ, AI Agent Deployment | An agent helps | Contracts in other lanes are caught for 12 seconds |
| Offline Founder, Business Continuity | Protection | The next mistake is free, for 20 seconds |

Removing duplicate records is a bonus round: Duplicate Data Cleanup.

## Brand

- The logo of CRM Experts Online stands on a page of its own before the title, made from the owner's file by the Game Studio.
- `CRMEXPERTSONLINE.COM` stands under it and at the end of a game. **To do before anything is published:** the owner checks this address
  in a browser. It could not be opened from where the game was made. The addresses of the other products are not in the game.
- Names and logos of CRM Experts Online and its products belong to their owner. The MIT license of this repository does not cover them.

## Levels

Garage Startup 1985, Small Business 1990, Growing Agency 1995, Corporate CRM 2000, Cloud Revolution 2010, Automation Era 2020, AI Revolution 2027,
Internet Apocalypse. Then endless play. The names and rising difficulty and hazards and backdrops (garage, shop, office, city, cloud, factory, robots, storm) are built, and so is endless play: after the win, fire goes on with the first quarter, everybody an eighth faster in each round, up to the sixth.

## Bonus rounds (built)

About 25 seconds each, 20 things, 500 points for each, nothing to lose. There are four kinds of play; the five names of the plan use them.

| Round | After | In the game |
|---|---|---|
| Duplicate Data Cleanup | Small Business 1990 | Four stand there, one is not like the others: hit that one, ten times, 1,000 points each |
| Invoice Collection | Growing Agency 1995 | Catch 20 contracts in all four lanes |
| Server Rescue | Cloud Revolution 2010 | Watch the counters light up, then go to them in the same order: 2 to 6 in a row |
| Pipeline Panic | Automation Era 2020 | Catch 20 contracts |
| AI Automation Challenge | AI Revolution 2027 | Hit 20 targets |

Every kind can stand after every level (level editor, or by words).

## Points

| For | Points | State |
|---|---|---|
| New lead | 100 | Built |
| Loyal customer | 200 | Built |
| Angry customer (support) | 300 | Built |
| Contract caught | 500 | Built |
| Renewal | 800 (the engine counts in hundreds; the plan said 750) | Built |
| Dodger | 800 | Built |
| Prospect, Ghost | 1,500 | Built |
| Creeper | 3,000 | Built |
| Enterprise | 1,000 | Built |
| VIP | 2,500 | Built |
| Perfect quarter | 5,000 | Built |
| Bonus round | up to 10,000 | Built |

Successes in a row: 5 count double, 10 three times, 20 four times, 30 five times. Cash is counted apart from points and shown only in the report.

## Rules that stay

- No registration, payment or contact data to play. No pop-ups, forms or advertisements during play.
- Nothing is published, posted or uploaded without the owner's approval. Every brand address is checked before it is published.
- No new running costs without approval.
- A test on real hardware is only claimed when it took place.
- The game comes before the branding.
- Title: provisional until a trademark check. The C64 title has at most 21 letters, so the full name stands below it.

## Try it

Game Studio, "Open CRM: THE GAME": it is built at once and can be played and changed. Or paste a whole description with headings. The studio takes over title, counters, customers and level
names, and lists what the engine can't do yet. The example file of the engine is stage 1 of this plan.
