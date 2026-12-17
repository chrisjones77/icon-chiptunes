#define STATUS 0
#define INIT 1
#define PLAY 2
#define RESTART 3
#define MUTE 4
#define SEEK 5
#define STOP 9

#define READY 0
#define RUNNING 1
#define PAUSED 2
#define COMPLETE 3

struct transport {
 int command, target;
 unsigned position, pitch;
 int state, muted, alarms, lpc_sent, faults, speech_join, available;
 unsigned passes, tones, underruns, gap, missed, pauses, resumes, mutes, seeks, restarts;
};
