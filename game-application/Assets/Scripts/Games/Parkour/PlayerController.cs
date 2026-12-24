using System.Collections;
using UnityEngine;

[RequireComponent(typeof(Rigidbody2D), typeof(SpriteRenderer))]
public class PlayerController : MonoBehaviour
{
    [SerializeField] ParkourConfig config;
    [SerializeField] MonoBehaviour signalBehaviour; // the object that implements IMuscleSignalSource
    [SerializeField] ParkourGame game;
    [SerializeField] GameAudioFeedback sounds; // optional: plays the jump sound
    IMuscleSignalSource signal;
    JumpTrigger trigger;
    Rigidbody2D rb;
    SpriteRenderer sprite;
    int groundContacts;

    public bool OnGround => groundContacts > 0; // read by PlayerAnimation

    void Awake()
    {
        signal = (IMuscleSignalSource)signalBehaviour;
        trigger = new JumpTrigger(config.jumpThreshold, config.rearmThreshold);
        rb = GetComponent<Rigidbody2D>();
        sprite = GetComponent<SpriteRenderer>();
        rb.gravityScale = config.gravityScale;
    }

    void Update()
    {
        bool contraction = trigger.Update(signal.Level);
        // always update, so its state stays correct
        {
            if (contraction && game.Running && OnGround)
            {
                // Unity 6: linearVelocity. On Unity 2022.3 use rb.velocity instead.
                rb.linearVelocity = new Vector2(0f, config.jumpVelocity);
                if (sounds != null) sounds.PlayJumpOrBoost();
            }
        }
    }

    // Called by an obstacle when it touches the runner. No game over: only a short flash.
    public void Stumble()
    {
        StopAllCoroutines();
        StartCoroutine(Flash());
    }

    IEnumerator Flash()
    {
        sprite.color = new Color(1f, 0.4f, 0.4f);
        yield return new WaitForSeconds(0.3f);
        sprite.color = Color.white;
    }

    void OnCollisionEnter2D(Collision2D c)
    {
        if (c.collider.CompareTag("Ground")) groundContacts++;
    }

    void OnCollisionExit2D(Collision2D c)
    {
        if (c.collider.CompareTag("Ground")) groundContacts = Mathf.Max(0, groundContacts - 1);
    }
}