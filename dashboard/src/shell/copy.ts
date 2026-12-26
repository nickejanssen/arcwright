// Every fixed word the shell screens show, in one place so it is reviewed in
// one place (spec 0095 Part L). Square-bracket values are filled in by the
// screens. No internal name or ID is ever part of these words.
//
// Vesper (D-173) is the players' employer: a fabulous old butler who runs The
// Redacted Group, written as "he", with game-show snark (D-171, D-188). Each of
// his lines also tells the player what to do next.

// "Ada", "Ada and Bo", "Ada, Bo and Cy".
export function nameList(names: readonly string[]): string {
  if (names.length <= 1) return names[0] ?? "";
  return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

function sleuths(n: number): string {
  return n === 1 ? "1 sleuth" : `${n} sleuths`;
}

export const copy = {
  brand: "NIGHTCAP",
  unnamedPlayer: "Guest",
  home: {
    phone: "Join on your phone.",
    phonePath: "/join",
    tv: "Open the game display on the TV.",
    tvPath: "/display/<game>",
  },
  agency: "The Redacted Group",
  waitingFor: (names: readonly string[]) => `Waiting for ${nameList(names)}`,
  lockedIn: "Locked in",

  // Vesper's box on the TV: one standing order per screen.
  vesper: {
    miniGameUnreachable:
      "I can't reach the game. Host, open Menu on your phone and tap Cancel mini-game.",
    engineUnreachable:
      "I can't reach the laptop running tonight's game. Check that the game window is still open on it.",
    name: "Vesper",
    lobby:
      "Welcome to The Redacted Group. Scan the square with your telephone, or enter the room code. We'll find you a desk.",
    lobbyReady:
      "We have enough to start. Host, tap Start game when everyone's here.",
    connecting: "One moment. I'm finding your room.",
    cannotReach: "We've lost the connection. I'll try again.",
    gameGone: "This evening is over. Start a new game on the computer.",
    ended: "Dismissed. Don't forget your coats.",
    playContinues: "Carry on. Follow your phone.",
    paused: "When everyone's back, open Menu on your phone and tap Resume.",
    story: "Follow along on the television.",
    choices: "Choose a lead. Your telephone shows the price.",
    huntChoices:
      "Choose a lead. Your telephone shows the price. Records are under Brief.",
    choicesNudge:
      "Time's nearly up. Finish your enquiries, then tap I'm ready.",
    briefing: "Read the rules on your telephone, then tap Got it.",
    miniGameOver: "The result's on the television. Have a look.",
    lastCall:
      "Last Call. Complete your four cards in private. Once you seal your report, it's final.",
    lastCallNudge:
      "One minute left. If you're satisfied with your report, seal it.",
    accused: "Let's see who each of you has accused.",
    truth: "And now, the truth. Host, tap Next when it sinks in.",
    timedTruth: "And now, the truth.",
    verdict: "There's the verdict. Host, tap Next when everyone's seen it.",
    postmortem:
      "Your performance reviews. Take them like professionals. Host, tap Next.",
    timedPostmortem: "Your performance reviews. Take them like professionals.",
    survey: "Three questions on your telephone, if you've a moment.",
  },

  // The host's own buttons, and what everyone else is told meanwhile.
  host: {
    next: "Next",
    startNow: "Start now",
    nextHint: "Tap Next when everyone has finished reading.",
    startNowHint: "Skips the wait for anyone still reading.",
    pageHint: "Tap Next for the next page on the TV.",
    waitingNext: (name: string) => `Waiting for ${name} to tap Next.`,
    theHost: "the host",
  },

  // The rules step before a timer starts.
  miniGameIntro: {
    kicker: "Mini-game time",
    prize: (prize: string) => `Up for grabs: ${prize}`,
    vesper: "Notebooks down. There's a prize to be won.",
    tie: "Dead heat. Nobody gets a sleuth.",
    win: (name: string) =>
      `${name} wins a sleuth. One more door before Last Call.`,
    tease: (game: string) =>
      `${game} is up next. One sleuth on the table. Finish your search.`,
  },
  briefing: {
    gotIt: "Got it",
    count: (done: number, total: number) => `Got it: ${done} of ${total}`,
    done: "Ready. Waiting for the others.",
    howItWorks: "How it works",
    demo: "Watch closely",
    loading: "Fetching the rules...",
    missing: "The rules didn't load. Tap Got it to continue without them.",
    lastCall: {
      title: "Last Call",
      hostLine:
        "Last Call. The police are at the door. Four cards: who, why, how, and your proof.",
      rules: [
        "Fill in every blank of your report on your phone.",
        "Pick the finding that proves it.",
        "Seal it before the clock runs out. Once it's sealed, it's final.",
        "Every blank must be right to solve the case.",
      ],
      demo: {
        prompt: "Your report",
        options: ["Choose an answer", "Choose your proof", "Seal report"],
        answer: 2,
        steps: [
          "Each blank is a choice on your phone.",
          "Add the finding that proves it.",
          "Once you seal your report, you can't change it.",
        ],
      },
    },
  },

  tv: {
    joinOnPhone: "Join on your phone",
    roomCode: "Room code",
    needsPlayers: (min: number) => `Needs ${min} or more players to start.`,
    readyToStart: (seated: number) =>
      `${seated} seated. The host can start the game.`,
    atTheTable: "At the table:",
    connecting: "Connecting...",
    opening: "Opening the office…",
    cannotReach: "Cannot reach the game. Trying again.",
    gameGone: "This game is no longer running.",
    playContinues: "Play continues.",
    gameOver: "The game has ended.",
    paused: "Paused",
    timeLeft: (clock: string) => `${clock} left in this part`,
    qrAlt: "QR code to join",
    soundIsOn: "Sound: on",
    soundIsOff: "Sound: off",
    soundTapToTurnOn: "Sound: tap to turn on",
    soundAsk: "Do you want sound? Your browser needs one tap first.",
    soundAskYes: "Turn sound on",
    soundAskNo: "No sound",
    fullScreen: "Full screen (F11)",
  },

  join: {
    nameLabel: "Your name",
    codeLabel: "Room code",
    submit: "Join",
    joining: "Joining...",
    errors: {
      noName: "Enter your name.",
      noCode: "Enter the room code.",
      badCode: "That code did not work. Check the TV.",
      roomFull: "This room is full.",
      started: "This game has started. Use the phone you joined with.",
      failed: "Something went wrong. Try again.",
      cannotSave:
        "This phone would not save your seat. Allow this site to store data, then tap Join again.",
      nameRefused:
        "That name can't go on my screen. Try another, then tap Join.",
      nameTooLong: "Use 16 characters or fewer, then tap Join.",
      nameTaken: "That name is taken. Try another, then tap Join.",
    },
    nameTakenOffer: (name: string, suggestion: string) =>
      `${name} is taken. ${suggestion}?`,
    joinAs: (name: string) => `Join as ${name}`,
    resuming: "Finding your seat...",
  },

  seated: {
    youAreIn: (name: string) => `You're hired, ${name}.`,
    waitingForHost:
      "Look at the TV while the others arrive. The host starts the game.",
    youAreHost: "You're the host. Start when everyone's here.",
    atTheTable: (names: string) => `At the table: ${names}`,
    eyesOnTv: "Eyes on the TV.",
    gameOver: "The game has ended.",
    gameGone: "This game is no longer running.",
    cannotRestoreSeat:
      "This tab could not open your seat. Reload this page to try again.",
    joinAgain: "Join another game",
    roomClosedNewCode: (code: string) =>
      `This room has closed. The new code is ${code}.`,
    roomClosed: "This room has closed. The new code is on the TV.",
  },

  paused: {
    phone: "Paused. Tap Menu, then Resume, when everyone is back.",
  },

  menu: {
    button: "Menu",
    title: "Menu",
    close: "Close",
    pause: "Pause",
    resume: "Resume",
    settings: "Settings",
    startGame: "Start game",
    starting: "Starting...",
    startFailed: "The game won't budge. Tap Start game again.",
    moveOn: "Move on",
    finishMiniGame: "Finish mini-game now",
    cancelMiniGame: "Cancel mini-game",
    endGame: "End game",
    handOver: "Make someone else host",
    working: "Working...",
    notAllowed: "Only the host can do that for now.",
    failed: "That did not work. Try again.",
    needsPlayers: (min: number) => `Needs ${min} or more players.`,
  },

  confirm: {
    moveOn: {
      text: "Move on now? This locks every saved report.",
      yes: "Lock and move on",
      no: "Keep waiting",
    },
    endGame: {
      text: "End the game for everyone? It cannot be restarted.",
      yes: "End game",
      no: "Keep playing",
    },
  },

  // The round screens (AW-332, the approved sample on issue #435). Square
  // brackets in the sample are filled in by the screens. The case and the arc
  // file supply the round title, the lines, the subject and choice labels and
  // the notebook text.
  round: {
    ready: "Tap I'm ready:",
    readyWord: "ready",
    notReadyWord: "not yet",
    speaker: (name: string) => `${name}:`,
    sleuths: (n: number) => (n === 1 ? "1 sleuth" : `${n} sleuths`),
    flush: (n: number, of: number) => `Flush ${n} of ${of}`,
    page: (n: number, of: number) => `Page ${n} of ${of}`,
    investigateOnPhones: "Sleuth on your phones.",
    eyesUp: "Eyes on the TV.",
    // The founder, 26 December 2026: say what is on the TV.
    tutorialOnTv: "The tutorial is on the TV.",
    timeRemaining: "Time remaining",
    imReady: "I'm ready",
    youAreReady: "You're ready.",
    briefPointer: "Open the Notebook to reread your brief.",
    sleuthWhere: "Sleuth where?",
    priceRule:
      "Choose a priced action. Undo within three seconds if time allows.",
    mapPriceRule:
      "Tap a pin for options. Pinch to zoom. Undo within three seconds if time allows.",
    left: (n: number) => `${sleuths(n)} left`,
    free: "free",
    costs: (n: number) => `costs ${sleuths(n)}`,
    done: "done, free to reread",
    kinds: {
      person: "Person",
      place: "Place",
      object: "Object",
      record: "Record",
    } as Readonly<Record<string, string>>,
    spend: (cost: number, left: number) =>
      cost === 0
        ? "This one is free. Sleuth it?"
        : `This costs ${sleuths(cost)}. You have ${left}. Sleuth it?`,
    spendIt: "Sleuth it",
    notNow: "Not now",
    noneLeft: "No sleuths left. Reread what you like, then tap I'm ready.",
    failed: "That did not work. Try again.",
    planLabel: (number: number, label: string, found: boolean) =>
      `${number}. ${label}${found ? ", you found something here" : ""}`,
    placeHeading: (number: number, label: string) => `${number}. ${label}`,
    closePlace: "Back to the map",
    peopleHeading: "People and their things",
    briefsHeading: "Briefs to read",
    foundHere: "You found:",
    share: "Show everyone",
    shareNote: "Everyone will see the finding's name and your name on the TV.",
    sharing: "Showing...",
    shared: "Shown on the TV.",
    shareFailed: "That did not reach the TV. Try again.",
    tvSquirm: (name: string, subject: string) =>
      `${name} made ${subject} squirm!`,
    tvShows: (name: string) => `${name} shows:`,
    tvSearched: (name: string) => `${name} searched:`,
    tvQuestioned: (name: string) => `${name} questioned:`,
    tvUnsearched: "Nobody has searched it yet.",
    tvUnspoken: "Nobody has spoken to them yet.",
    tvMoreShown: (n: number) => `and ${n} more shown`,
    tvMoreFinds: (n: number) => `+${n} more`,
    tvMoreMarks: (n: number) => `+${n}`,
    lockedNote: "Needs a find first.",
    lockedLabel: (number: number, label: string) =>
      `${number}. ${label}, needs a find first`,
    lockedTag: "needs a find first",
    timesUp: "Time's up. It's in your notebook.",
    expiredSearch: "Time's up. Check your notebook for any saved findings.",
    saved: "Saved to your notebook.",
    backToList: "Back to the list",
    tabNow: "Now",
    tabNotebook: "Notebook",
    ok: "OK",
    gettingGameReady: "Getting the game ready...",
    earnedInvestigation: "You earned an extra sleuth. Don't waste it.",
    noMiniGameInProgress: "No mini-game in progress.",
    miniGameUnavailable: "Could not reach the mini-game.",
    miniGameUnauthorized:
      "I can't reach your game. Rejoin the game if this continues.",
    miniGameCouldNotShow: "The mini-game could not be shown.",
    miniGameStalled: "That game jammed, so we're moving on. You saw nothing.",
  },

  // First-use help (AW-410): one idea each, in Vesper's voice.
  help: {
    dismiss: "Yes, boss",
    sleuths: {
      title: "Sleuths",
      text: "Sleuths pay for investigations. Check the price before you spend. Win mini-games to earn more.",
    },
    map: {
      title: "The map",
      text: "Tap a number to see what you can search there. I'd go myself, but I've just sat down.",
    },
    notebook: {
      title: "Your notebook",
      text: "Your findings are private. Tap one to read it again.",
    },
    share: {
      title: "Show everyone",
      text: "The TV shows your name and the finding's title. The rest of your notebook stays private.",
    },
  },

  // The site plan's title, the reason it changes and what each mark means.
  map: {
    title: "Where to snoop",
    why: "The map stays the same. Each round marks different places, so the numbers change.",
    keyLabel: "What the marks mean",
    key: {
      number: "A number is a place or thing to search. Tap it.",
      found: "Gold: you found something there.",
      picture: "The little picture is what you found.",
      locked: "Lock: you need another find first.",
      selected: "Ring: the one you have open.",
      agent: "A number on the TV: where that detective searched last.",
    },
    more: "People, briefs and place names",
    placesHeading: "On the map, by name",
    shownHeading: "Shown on the TV",
  },

  // A conversation with a person (AW-399 M3). Everything a person says is the
  // case's own words; these are only the screen's.
  talk: {
    back: "Back to the map",
    with: (name: string) => `Talking to ${name}`,
    you: "You",
    askHeading: "Ask them",
    askNote: "Questions are free once you are talking.",
    noQuestions: "That is all they will say for now.",
    showHeading: "Show a finding",
    showNote: "You get one. Pick the thing they will least like.",
    showButton: "Show a finding",
    showUsed: "You have shown them something already.",
    pickHeading: "Show them which finding?",
    nothingToShow: "You have no findings to show yet.",
    cancel: "Never mind",
    youShowed: (what: string) => `You showed them: ${what}`,
    caught: "They squirmed.",
    closed: "Time is up. You can still reread.",
    failed: "That did not work. Try again.",
    loading: "One moment...",
  },

  notebook: {
    title: "Notebook",
    found: (n: number) => `${n} found`,
    brief: (n: number) => `Brief (${n})`,
    latest: "Latest",
    round: (n: number) => `Round ${n}`,
    empty: "Nothing yet. Go and sleuth.",
    openingFacts: "Opening facts",
    starred: "Starred",
    star: (name: string) => `Star ${name}`,
  },

  endgame: {
    lastCall: "Last Call",
    lastCallPrompt: "Complete your report on your phone, then seal it.",
    locked: "Locked in",
    notLocked: "Still writing",
    yourTheory: "Your report",
    choose: "Choose...",
    proof: "Proof",
    saved: "Saved as you go.",
    reportCards: "Report cards",
    cardEmpty: "Choose",
    chooseFind: "Choose",
    noEvidence: "There is no finding to file for this card.",
    fileReport: "File my report",
    confirmFile:
      "Seal your report? You can't change it afterwards. Everyone will see who you named at the reveal.",
    sealReport: "Seal report",
    filed: "Report filed",
    filedEyesUp: "Eyes on the TV.",
    lock: "Seal my report",
    confirmLock: "Seal it? You can't change it after this.",
    noTheory: "No report was sealed.",
    retry: "Try again",
    accused: "The accused",
    accuses: (name: string, answer: string) => `${name} accuses ${answer}`,
    verdict: "The Verdict",
    caseUnsolved: "Case unsolved",
    caseSolved: "Case solved",
    cardCount: (right: number, size?: number | null) =>
      size
        ? `${right} of ${size}`
        : `${right} ${right === 1 ? "card" : "cards"} right`,
    duelNext: "Sudden death next",
    duelWatching: "Eyes on the TV. The tied detectives are playing.",
    nobodyWins: "The case wins",
    eveningWinner: "Winner of the evening",
    eveningShared: "Shared win",
    duelWinner: "Sudden death settled it.",
    duelShared: "Settled. The agency has to print more certificates.",
    duelUnavailable: "The duel ended early. You'll have to share the evening.",
    solved: (name: string) => `${name} solved it.`,
    notSolved: (name: string) => `${name} did not solve it.`,
    theirProof: (proof: string) => `Their proof: ${proof}`,
    nobody: "Nobody solved it. The case wins.",
    wonMore: (name: string) => `${name} won more mini-games.`,
    placedHigher: (name: string) => `${name} placed higher in the mini-games.`,
    sharedWin: "A tie. They share the win.",
    onlySolver: (name: string, size?: number | null) =>
      `${name} got ${size === 4 ? "all four cards" : "every card"} right. Nobody else did.`,
    closestWin: (name: string, right: number, size?: number | null) =>
      `Nobody solved it. ${name} got the most cards right: ${size ? `${right} of ${size}` : right}.`,
    tiedOnCards:
      "It's a tie on cards. Sudden death: one tap each, and the closest to the mark wins.",
    duelWonBy: (name: string) =>
      `It was a tie on cards. ${name} tapped closest to the mark and takes it.`,
    duelTiedTwice: "Sudden death tied twice, so the win is shared.",
    noneCloseEnough: "Nobody got two cards right, so nobody wins.",
    noOneSolved: "Nobody solved it, so nobody wins.",
    gotAway: "The culprit got away",
    rematch: "Play again and catch them.",
    youWin: "You win the evening",
    youShare: "You share the win",
    namesWin: (names: string[]) =>
      `${names.join(" and ")} ${names.length > 1 ? "share the win" : "wins the evening"}`,
    winnerTag: "Winner",
    sealedNote: "Your score's up. Which cards you got right stays secret.",
    right: "Right",
    wrong: "Wrong",
    postmortem: "Postmortem",
    toPlayer: (name: string) => `To ${name}:`,
  },

  // The thanks screen and the survey (spec 0095 screens 21 and 22).
  retry: {
    heading: "Play again: same agents",
    action: "Try again",
    enterCode: "Type the new code.",
    title: "Nearly Had Them",
    thanks: "Thank you for playing.",
  },

  survey: {
    thanks: "Answer three quick questions on your phone.",
    answered: "Answered",
    notYet: "Not yet",
    fun: "How fun was it?",
    detective: "Did you feel like a detective?",
    again: "Would you play again?",
    yes: "Yes",
    maybe: "Maybe",
    no: "No",
    comment: "Anything else? (optional)",
    send: "Send",
    sent: "Sent. You can change your answers and send again.",
  },

  settings: {
    title: "Settings",
    back: "Back",
    textSize: "Text size",
    textSizes: { normal: "Normal", large: "Large", xlarge: "Extra large" },
    reduceMotion: "Reduce motion",
    motion: { system: "Follow my phone", always: "Always" },
    roomCode: (code: string) => `Room code: ${code}`,
    rejoinLink: "Rejoin link",
    copyLink: "Copy link",
    copied: "Copied",
  },
} as const;
