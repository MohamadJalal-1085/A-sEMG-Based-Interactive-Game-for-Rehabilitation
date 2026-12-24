using UnityEngine;

// Plays a short looping animation on an obstacle picture (for example the guardian breathing).
// It only changes the picture. Moving, hitting and scoring stay in Obstacle.cs.
[RequireComponent(typeof(SpriteRenderer))]
public class ObstacleAnimation : MonoBehaviour
{
    [SerializeField] Sprite[] frames;
    [SerializeField] float framesPerSecond = 4f;

    SpriteRenderer sprite;
    float clock;

    void Awake() { sprite = GetComponent<SpriteRenderer>(); }

    void Update()
    {
        if (frames.Length == 0) return;
        clock += Time.deltaTime; // stands still during Pause, because the game time stops
        sprite.sprite = frames[(int)(clock * framesPerSecond) % frames.Length];
    }
}
