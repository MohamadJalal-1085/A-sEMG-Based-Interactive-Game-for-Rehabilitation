using UnityEngine;

public class ObstacleSpawner : MonoBehaviour
{
    [SerializeField] ParkourConfig config;
    [SerializeField] ParkourGame game;
    [SerializeField] Obstacle obstaclePrefab;
    [SerializeField] Obstacle guardianPrefab;                 // second obstacle: same size and speed, other picture
    [SerializeField, Range(0f, 1f)] float guardianChance = 0.35f; // 0 = never, 1 = always
    [SerializeField] Transform player;
    [SerializeField] Coin coinPrefab;
    [SerializeField] float coinSpacing = 0.75f;   // sideways distance between the 3 coins
    [SerializeField] float coinHeight = 1.73f;    // above groundTopY: only a jump reaches it
    [SerializeField] float middleCoinExtra = 0.3f; // the middle coin is a little higher
    [SerializeField] float spawnX = 10f;          // just outside the right edge of the screen
    [SerializeField] float groundTopY = -3f;      // y of the top surface of the ground

    float timeToNext;
    bool active;

    public void StartSpawning()
    {
        active = true;
        timeToNext = 2f; // short lead-in before the first obstacle
    }

    public void StopSpawning() { active = false; }

    void Update()
    {
        if (!active || !game.Running) return;
        timeToNext -= Time.deltaTime;
        if (timeToNext > 0f) return;
        Spawn();
    }

    void Spawn()
    {
        timeToNext = config.minGapSeconds + Random.Range(0f, config.maxExtraGapSeconds);
        var pos = new Vector3(spawnX, groundTopY + config.obstacleHeight / 2f, 0f);
        bool guardian = guardianPrefab != null && Random.value < guardianChance;
        Obstacle o = Instantiate(guardian ? guardianPrefab : obstaclePrefab, pos, Quaternion.identity);
        o.Init(game, player, config);

        if (coinPrefab != null && Random.value < config.coinChance) SpawnCoins(pos.x);
    }

    // Three coins in a small arc over the obstacle, so the jump that clears it also collects them.
    // There are never coins between obstacles, because that time is for resting.
    void SpawnCoins(float obstacleX)
    {
        for (int i = -1; i <= 1; i++)
        {
            float y = groundTopY + coinHeight + (i == 0 ? middleCoinExtra : 0f);
            Coin coin = Instantiate(coinPrefab, new Vector3(obstacleX + i * coinSpacing, y, 0f), Quaternion.identity);
            coin.Init(game, config);
        }
    }
}