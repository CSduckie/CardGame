using UnityEngine;
using UnityEngine.Rendering;
using DG.Tweening;
public class SlotController : MonoBehaviour
{
    [Header("slot信息")]
    public int value;
    public bool isMultiply = false;
    public bool isEmpty = true;
    public Card currentCard;
    public bool isSpecial = false;
    public SpecialGridType specialGridType;
    
    [Header("slot自己的坐标位置")]
    public int Raw, Column;

    [Header("slot的视觉效果")]
    public Material activeMaterial;
    public Material normalMaterial;
    public Material NotAblePutMaterial;

    [Header("特殊地格图标")]
    public SpriteRenderer specialGridIcon;
    public SpriteRenderer specialGridBackground;
    public Sprite coldIcon;
    public Sprite towerIcon;
    public Sprite poisonIcon;
    public Sprite trapIcon;
    public Sprite startingPointWarningIcon;

    private bool isStartingPointWarning;

    //实例化的材质，用于动态更新材质动画
    private Material activeMatInstance;
    private Material NotAblePutMatInstance;
    public void Init(int _raw, int _column)
    {
        Raw = _raw;
        Column = _column;
        // 记录当前 slot 默认使用的线材质，作为 normal 状态的模板
        normalMaterial = GetComponentInChildren<LineRenderer>().sharedMaterial;
        RefreshSpecialGridIcon();
    }

    public void SetSpecialGrid(SpecialGridType type)
    {
        specialGridType = type;
        isSpecial = type != SpecialGridType.None;
        RefreshSpecialGridIcon();
    }

    public void ClearSpecialGrid()
    {
        SetSpecialGrid(SpecialGridType.None);
    }

    public void SetStartingPointWarning(bool isWarning)
    {
        isStartingPointWarning = isWarning;
        RefreshSpecialGridIcon();
    }

    public void RefreshSpecialGridIcon()
    {
        // 根图片只用于确定格子边框尺寸，特殊效果由独立图标和底色显示。
        var slotRenderer = GetComponent<SpriteRenderer>();
        if (slotRenderer != null)
        {
            slotRenderer.color = new Color(1, 1, 1, 0);
        }
        Sprite icon = null;
        Color backgroundColor = Color.clear;
        if (isStartingPointWarning)
        {
            icon = startingPointWarningIcon;
            backgroundColor = new Color(1f, 0f, 0f, 0.75f);
        }
        else if (isSpecial)
        {
            switch (specialGridType)
            {
                case SpecialGridType.Cold:
                    icon = coldIcon;
                    backgroundColor = new Color(0f, 0f, 1f, 0.45f);
                    break;
                case SpecialGridType.Tower:
                    icon = towerIcon;
                    backgroundColor = new Color(1f, 0f, 0f, 0.45f);
                    break;
                case SpecialGridType.Posion:
                    icon = poisonIcon;
                    backgroundColor = new Color(0f, 1f, 0f, 0.45f);
                    break;
                case SpecialGridType.Trap:
                    icon = trapIcon;
                    backgroundColor = new Color(1f, 1f, 0f, 0.45f);
                    break;
            }
        }

        if (specialGridBackground != null)
        {
            specialGridBackground.color = backgroundColor;
            specialGridBackground.enabled = backgroundColor.a > 0f;
        }

        if (specialGridIcon == null) return;
        specialGridIcon.sprite = icon;
        specialGridIcon.color = Color.white;
        specialGridIcon.enabled = icon != null;
        if (slotRenderer != null)
        {
            // Boss 预警显示在卡牌上方；取消时回到普通地格图标层。
            specialGridIcon.sortingOrder = slotRenderer.sortingOrder + (isStartingPointWarning ? 5 : 0);
        }
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (other.gameObject.CompareTag("Card") && PlayerHandManager.instance.isDraggingCard)
        {
            if (isEmpty)
            {
                // 设置当前悬停的 slot
                PlayerHandManager.instance.currentHoveredSlot = this;
                PlayerHandManager.instance.hasSlot = true;
            }
        }
    }

    private void OnTriggerStay2D(Collider2D other)
    {
        if (other.gameObject.CompareTag("Card") && PlayerHandManager.instance.isDraggingCard)
        {
            if (isEmpty && PlayerHandManager.instance.currentHoveredSlot != this)
            {
                // 如果当前 slot 是空的，更新悬停的 slot
                PlayerHandManager.instance.currentHoveredSlot = this;
                PlayerHandManager.instance.hasSlot = true;
            }
        }
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (other.gameObject.CompareTag("Card"))
        {
            // 如果离开的卡牌是当前悬停的 slot，清除引用
            if (PlayerHandManager.instance.currentHoveredSlot == this)
            {
                PlayerHandManager.instance.currentHoveredSlot = null;
                PlayerHandManager.instance.hasSlot = false;
            }
        }
    }

    public void PlaceCard(Card card)
    {
        if (isEmpty)
        {
            currentCard = card;
            //设置卡牌的位置，大小，父物体
            currentCard.currentSequence?.Kill();
            currentCard.transform.DOKill();
            currentCard.transform.SetParent(transform);
            currentCard.transform.localPosition = Vector3.zero;
            currentCard.transform.localRotation = Quaternion.identity;
            currentCard.transform.DOScale(Vector3.one * currentCard.slotScale, 0.18f);
            currentCard.GetComponent<SortingGroup>().sortingOrder = 5;
            isEmpty = false;
            // Debug.Log($"Place Card at Slot ({Raw}, {Column})");
        }
    }
}
