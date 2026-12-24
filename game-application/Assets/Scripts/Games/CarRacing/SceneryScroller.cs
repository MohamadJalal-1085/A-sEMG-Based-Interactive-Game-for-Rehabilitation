using UnityEngine;

public class SceneryScroller : MonoBehaviour
{
    [SerializeField] CarRacingGame game;
    [SerializeField] Transform[] items;
    [SerializeField] float speedMultiplier = 1f;
    [SerializeField] float respawnY = 6.5f;
    [SerializeField] float bottomY = -6.5f;
    [SerializeField] float minX = -7.5f;
    [SerializeField] float maxX = 7.5f;
    [SerializeField] bool avoidRoadCenter;
    [SerializeField] float roadHalfWidth = 2.8f;

    void Update()
    {
        if (game == null || items == null) return;

        float dy = game.Speed * speedMultiplier * Time.deltaTime;
        if (dy <= 0f) return;

        for (int i = 0; i < items.Length; i++)
        {
            Transform item = items[i];
            if (item == null) continue;

            Vector3 pos = item.position;
            pos.y -= dy;

            if (pos.y < bottomY)
            {
                pos.y = respawnY + Random.Range(0f, 2.5f);
                pos.x = PickRandomX();
            }

            item.position = pos;
        }
    }

    float PickRandomX()
    {
        float x = Random.Range(minX, maxX);
        if (!avoidRoadCenter) return x;

        if (Mathf.Abs(x) < roadHalfWidth)
        {
            bool goLeft = Random.value < 0.5f;
            x = goLeft ? Random.Range(minX, -roadHalfWidth) : Random.Range(roadHalfWidth, maxX);
        }

        return x;
    }
}