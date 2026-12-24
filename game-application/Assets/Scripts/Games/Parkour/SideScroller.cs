using UnityEngine;

// Slides a repeating picture (floor or wall) to the left so the player seems to run.
// The picture repeats every "repeatWidth" units, so it can jump back by that amount without being noticed.
[RequireComponent(typeof(SpriteRenderer))]
public class SideScroller : MonoBehaviour
{
    [SerializeField] ParkourGame game;
    [SerializeField] ParkourConfig config;
    [SerializeField] float speedFactor = 1f; // 1 = same speed as the obstacles, smaller = looks further away

    float repeatWidth, startX, moved;

    void Awake()
    {
        repeatWidth = GetComponent<SpriteRenderer>().sprite.bounds.size.x;
        startX = transform.position.x;
    }

    void Update()
    {
        if (!game.Running) return; // paused or finished: stand still

        moved = Mathf.Repeat(moved + config.runSpeed * speedFactor * Time.deltaTime, repeatWidth);

        // Stay within half a repeat of the start, so the edges never come into view.
        float offset = moved > repeatWidth / 2f ? repeatWidth - moved : -moved;
        Vector3 p = transform.position;
        p.x = startX + offset;
        transform.position = p;
    }
}
