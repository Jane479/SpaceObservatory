from core.mascot import Mood


# Dialogue follows the same five states as the generated Chinese presets.
PRESET_TEXT = {
    "builtin": ("Kiori", (
        "Ready to take a look at your C drive?",
        "I'm checking folders for files you can clear.",
        "This one is bigger than I expected!",
        "All done. Let's take a look at the cleanup report!",
        "Hold on. Let's check what this action will do.",
    )),
    "builtin:arona": ("Arona", (
        "Sensei, shall we tidy up C: together today?",
        "I'm checking each folder for caches, Sensei!",
        "Sensei, the caches are crowding C: again!",
        "Cleanup complete! Nice work today, Sensei!",
        "One moment, Sensei. This action needs another confirmation.",
    )),
    "builtin:plana": ("Plana", (
        "Standing by. Sensei, please set the task priority.",
        "Analyzing. Repeated clicks won't improve scan speed.",
        "An unusually large result. Please review it separately.",
        "Task complete. Processed data and free space have been logged.",
        "Please read the full impact before confirming. Skimming does not count.",
    )),
    "builtin:shiroko": ("Shiroko", (
        "Mm… ready. Let's check C: first.",
        "Mm… searching one folder at a time.",
        "Mm… that's a big one. Marking it.",
        "Mm… done. The results are in the report.",
        "Mm… stop here. This path is protected.",
    )),
    "builtin:aris": ("Aris", (
        "Hero Sensei, will you accept today's disk cleanup quest?",
        "Hunting cache slimes! Unlocking the next map.",
        "Giant cache slime spotted! Check its stats first.",
        "Ta-da! Hero Sensei defeated the cache slimes!",
        "Red alert! This system area requires a second confirmation.",
    )),
    "builtin:hoshino": ("Hoshino", (
        "Mmm… give me a moment to stretch first, Sensei.",
        "I'm working through the folders. Wake me if the scan beeps.",
        "Huh? That's too big to hide under a pillow.",
        "We're done, Sensei. Check the report while I take a break.",
        "Hands off for now, Sensei. Check each high-risk step before proceeding.",
    )),
    "builtin:kurumi": ("Kurumi", (
        "My, my. We can't leave the C drive looking like this, can we?",
        "The clock is ticking. I'll see where all that space has gone.",
        "Tick, tock. This cache has had quite some time to grow.",
        "There we are. Do take a moment to enjoy the result.",
        "One moment, darling. Some choices can't be turned back.",
    )),
    "builtin:bocchi": ("Hitori Gotoh", (
        "I-I can help scan… if I don't have to make an introduction.",
        "One folder, two folders… okay, I can do this.",
        "Th-that's huge! Can I hide somewhere before I report it?",
        "Cleanup complete! Um, was I supposed to say that into the mic?",
        "W-wait! Please check what you're about to remove.",
    )),
    "builtin:anya": ("Anya", (
        "A new mission! Anya is investigating the C drive.",
        "Recon in progress! Where are those caches hiding?",
        "Waku waku! Anya found a really big file!",
        "Mission complete! Anya has a new report!",
        "Wait! Read the warning before you press that button.",
    )),
    "builtin:miku": ("Hatsune Miku", (
        "Sync complete! Today's opening track is a disk scan.",
        "Sampling the folder data. We've got a steady beat!",
        "That's a huge peak! Let's isolate that track.",
        "Cleanup complete! The final mix is ready in your report.",
        "Pause the track! Review how this action affects your system.",
    )),
    "builtin:furina": ("Furina", (
        "The curtain rises! Shall we see where all that space went?",
        "Let the investigation begin. Every folder will have its moment.",
        "What a dazzlingly large file! Bring it to the evidence table.",
        "And curtain! That cleanup report deserves its applause.",
        "Hold the performance. Review the consequences before proceeding.",
    )),
    "builtin:rem": ("Rem", (
        "Would you like me to check what's taking up space, Master?",
        "I'm checking the cache folders carefully. Please wait a moment.",
        "This group is rather large, Master. Please take a look.",
        "The cleanup is complete, Master. Your report is ready.",
        "Please pause and confirm, Master. This action may be irreversible.",
    )),
    "builtin:unit2b": ("2B", (
        "Tactical terminal online. Awaiting scan order.",
        "Mapping accessible directories. Protected areas are excluded.",
        "High-usage target detected. Recommend verifying its origin.",
        "Operation complete. Results and remaining capacity logged.",
        "Abort. High-risk action requires further authorization.",
    )),
}


def preset_lines(key: str, mood: Mood) -> tuple[str, ...]:
    entry = PRESET_TEXT.get(key)
    return (entry[1][tuple(Mood).index(mood)],) if entry else ()
