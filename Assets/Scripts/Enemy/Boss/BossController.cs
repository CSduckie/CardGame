using System.Collections.Generic;
using UnityEngine;

public class BossController : EnemyController
{
    [Header("起始点攻击")]
    [Min(1)] public int attackInterval = 2;
    public Color warningColor = new Color(1f, 0f, 0f, 0.75f);

    public int playerTurnCount { get; private set; }
    public bool isStartingPointAttackArmed { get; private set; }

    private GamePlayPanel gamePlayPanel;
    private readonly Dictionary<SlotController, Color> originalSlotColors = new();

    public override void SetUpEnemy()
    {
        // Boss scenes can be opened directly in the editor, where the battle UI may
        // not have been activated by TurnBaseManager yet. Ensure EnemyUI is visible
        // before the shared enemy setup tries to locate it.
        if (GameManager.Instance != null && GameManager.Instance.gamePlayPanel != null)
        {
            GameManager.Instance.ActiveGamePlayUI();
        }

        base.SetUpEnemy();

        playerTurnCount = 0;
        isStartingPointAttackArmed = false;

        SubscribeToTurnEvents();
        ClearStartingPointWarning();
    }

    private void OnDisable()
    {
        UnsubscribeFromTurnEvents();
        ClearStartingPointWarning();
    }

    private void SubscribeToTurnEvents()
    {
        UnsubscribeFromTurnEvents();

        if (GameManager.Instance == null || GameManager.Instance.gamePlayPanel == null)
        {
            return;
        }

        gamePlayPanel = GameManager.Instance.gamePlayPanel;
        gamePlayPanel.PlayerTurnStarted += OnPlayerTurnStarted;
        gamePlayPanel.BeforePlayerTurnEnd += OnBeforePlayerTurnEnd;
    }

    private void UnsubscribeFromTurnEvents()
    {
        if (gamePlayPanel == null)
        {
            return;
        }

        gamePlayPanel.PlayerTurnStarted -= OnPlayerTurnStarted;
        gamePlayPanel.BeforePlayerTurnEnd -= OnBeforePlayerTurnEnd;
        gamePlayPanel = null;
    }

    private void OnPlayerTurnStarted()
    {
        playerTurnCount++;
        isStartingPointAttackArmed = playerTurnCount % Mathf.Max(1, attackInterval) == 0;

        if (isStartingPointAttackArmed)
        {
            ShowStartingPointWarning();
        }
        else
        {
            ClearStartingPointWarning();
        }
    }

    private void OnBeforePlayerTurnEnd()
    {
        if (!isStartingPointAttackArmed)
        {
            return;
        }

        ResolveStartingPointAttack();
    }

    public void ResolveStartingPointAttack()
    {
        GameBoardController gameBoard = GetGameBoard();
        if (gameBoard == null)
        {
            return;
        }

        List<Card> cardsToDestroy = new();

        foreach (SlotController slot in gameBoard.GetComponentsInChildren<SlotController>())
        {
            if (slot.Column == 1 && slot.currentCard != null)
            {
                cardsToDestroy.Add(slot.currentCard);
            }
        }

        ClearStartingPointWarning();
        isStartingPointAttackArmed = false;

        foreach (Card card in cardsToDestroy)
        {
            if (card != null)
            {
                card.DestroyCard(card);
            }
        }

        cardsToDestroy.Clear();

        if (GameManager.Instance != null && GameManager.Instance.gamePlayPanel != null)
        {
            GameManager.Instance.gamePlayPanel.UpdateDamageUI();
            gameBoard.UpdateEnemyPredictHealth();
        }
    }

    private void ShowStartingPointWarning()
    {
        GameBoardController gameBoard = GetGameBoard();
        if (gameBoard == null)
        {
            return;
        }

        ClearStartingPointWarning();

        foreach (SlotController slot in gameBoard.GetComponentsInChildren<SlotController>())
        {
            if (slot.Column != 1)
            {
                continue;
            }

            SpriteRenderer slotRenderer = slot.GetComponent<SpriteRenderer>();
            if (slotRenderer == null)
            {
                continue;
            }

            originalSlotColors[slot] = slotRenderer.color;
            slotRenderer.color = warningColor;
        }
    }

    private void ClearStartingPointWarning()
    {
        foreach (KeyValuePair<SlotController, Color> slotColor in originalSlotColors)
        {
            if (slotColor.Key != null)
            {
                SpriteRenderer slotRenderer = slotColor.Key.GetComponent<SpriteRenderer>();
                if (slotRenderer != null)
                {
                    slotRenderer.color = slotColor.Value;
                }
            }
        }

        originalSlotColors.Clear();
    }

    private GameBoardController GetGameBoard()
    {
        if (GameManager.Instance != null && GameManager.Instance.gameBoardController != null)
        {
            return GameManager.Instance.gameBoardController;
        }

        return FindFirstObjectByType<GameBoardController>();
    }
}
