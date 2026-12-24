using UnityEngine;

// A spinning coin above an obstacle. It moves with the obstacles and gives points when the player touches it.
[RequireComponent(typeof(SpriteRenderer))]
public class Coin : MonoBehaviour
{
    [SerializeField] Sprite[] frames;
    [SerializeField] float framesPerSecond = 10f; // how fast it spins

    ParkourGame game;
    SpriteRenderer sprite;
    float speed, clock;
    bool taken;

    public void Init(ParkourGame game, ParkourConfig config)
    {
        this.game = game;
        speed = config.runSpeed; // same speed as the obstacles
        sprite = GetComponent<SpriteRenderer>();
    }

    void Update()
    {
        if (game == null || !game.Running) return; // frozen while paused or finished
        transform.Translate(Vector3.left * speed * Time.deltaTime, Space.World);

        if (frames.Length > 0)
        {
            clock += Time.deltaTime;
            sprite.sprite = frames[(int)(clock * framesPerSecond) % frames.Length];
        }

        if (transform.position.x < -12f) Destroy(gameObject); // missed coins cost nothing
    }

    void OnTriggerEnter2D(Collider2D other)
    {
        if (taken || game == null || !game.Running || !other.CompareTag("Player")) return;
        taken = true;
        game.CollectCoin();
        Destroy(gameObject);
    }
}
