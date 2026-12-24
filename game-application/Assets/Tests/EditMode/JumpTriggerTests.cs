using NUnit.Framework;
public class JumpTriggerTests
{
    [Test]
    public void FiresOnceThenNeedsRelaxation()
    {
        var t = new JumpTrigger(0.6f, 0.3f);
        Assert.IsFalse(t.Update(0.2f));   // relaxed
        Assert.IsTrue(t.Update(0.7f));    // crosses the threshold: jump
        Assert.IsFalse(t.Update(0.9f));   // still contracting: no second jump
        Assert.IsFalse(t.Update(0.5f));   // above the re-arm level: still disarmed
        Assert.IsFalse(t.Update(0.2f));   // relaxed: re-armed now
        Assert.IsTrue(t.Update(0.65f));   // next contraction jumps again
    }
}