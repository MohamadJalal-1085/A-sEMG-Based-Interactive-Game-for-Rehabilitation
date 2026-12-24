using UnityEngine;

public class RoadScroller : MonoBehaviour
{
    [SerializeField] CarRacingGame game;
    [SerializeField] Transform[] stripes;
    [SerializeField] float spacing = 2.5f;
    [SerializeField] float bottomY = -6f; // just below the bottom edge of the screen

    float span;

    void Start()
    {
        span = stripes.Length * spacing;
        for (int i = 0; i < stripes.Length; i++)
        {
            Vector3 p = stripes[i].position;
            p.y = bottomY + i * spacing;
            stripes[i].position = p;
        }
    }

    void Update()
    {
        float dy = game.Speed * Time.deltaTime;
        if (dy <= 0f) return; // paused or finished: the road stands still

        for (int i = 0; i < stripes.Length; i++)
        {
            Vector3 p = stripes[i].position;
            p.y -= dy;
            while (p.y < bottomY) p.y += span;
            stripes[i].position = p;
        }
    }
}