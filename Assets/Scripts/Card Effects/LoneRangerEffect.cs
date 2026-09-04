using System.Collections;
using UnityEngine;

[CreateAssetMenu(fileName = "LoneRangerEffect", menuName = "Card Effects/LoneRangerEffect")]
public class LoneRangerEffect : Effect
{
    public override void Execute(Card from)
    {
        RefreshAttack(from);
        from.StartCoroutine(MonitorColumn(from));
    }

    public override void ExecuteOnTurnEnd(Card from)
    {
        RefreshAttack(from);
    }

    public override void ExecuteOnDestroy(Card from) { }

    public override void ExecuteOnOtherCardsDie(Card from)
    {
        RefreshAttack(from);
    }

    private IEnumerator MonitorColumn(Card from)
    {
        while (from != null)
        {
            RefreshAttack(from);
            yield return null;
        }
    }

    private void RefreshAttack(Card from)
    {
        if (from == null || from.cardData == null || from.attackText == null)
        {
            return;
        }

        GameBoardController gameBoard = from.GetComponentInParent<GameBoardController>();
        if (gameBoard == null)
        {
            return;
        }

        SlotController currentSlot = null;
        int cardsInColumn = 0;

        foreach (SlotController slot in gameBoard.GetComponentsInChildren<SlotController>())
        {
            if (slot.currentCard == from)
            {
                currentSlot = slot;
            }
        }

        if (currentSlot == null)
        {
            return;
        }

        foreach (SlotController slot in gameBoard.GetComponentsInChildren<SlotController>())
        {
            if (slot.Column == currentSlot.Column && slot.currentCard != null)
            {
                cardsInColumn++;
            }
        }

        int baseAttack = cardsInColumn == 1 ? value : from.cardData.Attack;
        int newAttack = baseAttack + from.cardAttackModifier;

        if (currentSlot.isMultiply)
        {
            newAttack *= currentSlot.value;
        }
        else
        {
            newAttack += currentSlot.value;
        }

        if (currentSlot.isSpecial && !from.isIgnoreSlotEffect)
        {
            switch (currentSlot.specialGridType)
            {
                case SpecialGridType.Tower:
                    newAttack += 2;
                    break;
                case SpecialGridType.Posion:
                    newAttack /= 2;
                    break;
            }
        }

        if (from.isIgnoreModifier || from.attackText.text == newAttack.ToString())
        {
            return;
        }

        from.attackText.text = newAttack.ToString();

        if (from.isPlaced && GameManager.Instance != null && GameManager.Instance.gamePlayPanel != null)
        {
            GameManager.Instance.gamePlayPanel.UpdateDamageUI();
            gameBoard.UpdateEnemyPredictHealth();
        }
    }
}
