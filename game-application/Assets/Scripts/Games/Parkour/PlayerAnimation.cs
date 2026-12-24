using UnityEngine;

// Shows the running pictures on the ground and the jump picture in the air.
// It only changes what the player looks like, never how the player moves.
[RequireComponent(typeof(SpriteRenderer))]
public class PlayerAnimation : MonoBehaviour
{
    [SerializeField] ParkourGame game;
    [SerializeField] PlayerController player;
    [SerializeField] Sprite[] runFrames;
    [SerializeField] Sprite jumpFrame;
    [SerializeField] float framesPerSecond = 10f; // how fast the legs move

    SpriteRenderer sprite;
    float clock;

    void Awake() { sprite = GetComponent<SpriteRenderer>(); }

    void Update()
    {
        if (!game.Running || runFrames.Length == 0) return; // paused or finished: keep the current picture

        if (!player.OnGround)
        {
            sprite.sprite = jumpFrame;
            clock = 0f; // start from the first running picture after landing
            return;
        }

        clock += Time.deltaTime;
        int frame = (int)(clock * framesPerSecond) % runFrames.Length;
        sprite.sprite = runFrames[frame];
    }
}
