using UnityEngine;

public class Obstacle : MonoBehaviour
{
    ParkourGame game;
    Transform player;
    float speed, halfWidth, playerHalfWidth;
    bool hit, resolved;

    public void Init(ParkourGame game, Transform player, ParkourConfig config)
    {
        this.game = game;
        this.player = player;
        speed = config.runSpeed;
        transform.localScale = new Vector3(config.obstacleWidth, config.obstacleHeight, 1f);
        halfWidth = config.obstacleWidth / 2f;
        playerHalfWidth = player.GetComponent<Collider2D>().bounds.extents.x;
    }

    void Update()
    {
        if (game == null || !game.Running) return; // frozen while paused or finished
        transform.Translate(Vector3.left * speed * Time.deltaTime, Space.World);

        // Once the obstacle is fully behind the runner, report the result exactly once.
        if (!resolved && transform.position.x + halfWidth < player.position.x - playerHalfWidth)
        {
            resolved = true;
            game.ReportObstacle(!hit); // cleared only if it never touched the player
        }

        if (transform.position.x < -12f) Destroy(gameObject);
    }

    void OnTriggerEnter2D(Collider2D other)
    {
        if (hit || !other.CompareTag("Player")) return;
        hit = true;
        other.GetComponent<PlayerController>().Stumble();
    }
}