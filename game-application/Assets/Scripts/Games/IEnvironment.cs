using System;

public interface IEnvironment
{
    void Load();
    void Begin();
    void Pause();
    void Resume();
    void End();

    bool Running { get; }
    int Score { get; }
    int GoalsMet { get; }
    int GoalsTotal { get; }
    float ElapsedSeconds { get; }
    float PeakLevel { get; }
    int BestEffortPercent { get; }

    event Action TimerFinished;

    void ShowMessage(string text);
}