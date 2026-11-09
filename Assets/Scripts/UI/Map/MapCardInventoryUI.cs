using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public class MapCardInventoryUI : MonoBehaviour
{
    [Header("场景")]
    [SerializeField] private string mapSceneName = "Map";

    [Header("UI")]
    [SerializeField] private GameObject cardCountPanel;
    [SerializeField] private GameObject openHint;
    [SerializeField] private RectTransform cardContent;
    [SerializeField] private TextMeshProUGUI emptyLibraryText;

    [Header("卡牌展示")]
    [SerializeField] private CardTemplet cardTemplatePrefab;
    [SerializeField] private TMP_FontAsset amountFont;
    [SerializeField] private Sprite amountBadgeSprite;

    [Header("数据")]
    [SerializeField] private CardManager cardManager;

    private bool wasOnMap;
    private readonly List<GameObject> spawnedCards = new();

    private void Awake()
    {
        if (cardCountPanel != null)
        {
            cardCountPanel.SetActive(false);
        }
    }

    private void OnEnable()
    {
        wasOnMap = IsMapSceneActive();
        UpdateMapVisibility(wasOnMap);
    }

    private void Update()
    {
        bool isOnMap = IsMapSceneActive();
        if (isOnMap != wasOnMap)
        {
            wasOnMap = isOnMap;
            UpdateMapVisibility(isOnMap);
        }

        if (isOnMap && Input.GetKeyDown(KeyCode.I))
        {
            ToggleCardCountPanel();
        }
    }

    public void ToggleCardCountPanel()
    {
        if (cardCountPanel == null || !IsMapSceneActive())
        {
            return;
        }

        bool shouldOpen = !cardCountPanel.activeSelf;
        cardCountPanel.SetActive(shouldOpen);

        if (openHint != null)
        {
            openHint.SetActive(!shouldOpen);
        }

        if (shouldOpen)
        {
            RefreshCardCollection();
        }
    }

    public void RefreshCardCollection()
    {
        ClearSpawnedCards();

        if (cardContent == null || cardTemplatePrefab == null)
        {
            return;
        }

        if (cardManager == null)
        {
            cardManager = FindFirstObjectByType<CardManager>();
        }

        Dictionary<CardDataSO, int> cardAmounts = new();
        List<CardDataSO> cardOrder = new();

        if (cardManager != null && cardManager.currentLibrary != null &&
            cardManager.currentLibrary.cardLibraryList != null)
        {
            foreach (CardLibraryEntry entry in cardManager.currentLibrary.cardLibraryList)
            {
                if (entry.cardData == null || entry.amount <= 0)
                {
                    continue;
                }

                if (!cardAmounts.ContainsKey(entry.cardData))
                {
                    cardAmounts.Add(entry.cardData, 0);
                    cardOrder.Add(entry.cardData);
                }

                cardAmounts[entry.cardData] += entry.amount;
            }
        }

        foreach (CardDataSO cardData in cardOrder)
        {
            CreateCardEntry(cardData, cardAmounts[cardData]);
        }

        if (emptyLibraryText != null)
        {
            emptyLibraryText.gameObject.SetActive(cardOrder.Count == 0);
        }

        LayoutRebuilder.ForceRebuildLayoutImmediate(cardContent);
    }

    private void CreateCardEntry(CardDataSO cardData, int amount)
    {
        CardTemplet card = Instantiate(cardTemplatePrefab, cardContent);
        card.name = string.Concat(cardData.cardName, " Card Entry");
        card.transform.localScale = Vector3.one;
        card.InitCard(cardData);
        ConfigureCardName(card, cardData);

        if (card.cardButton != null)
        {
            card.cardButton.enabled = false;
        }

        foreach (Graphic graphic in card.GetComponentsInChildren<Graphic>(true))
        {
            graphic.raycastTarget = false;
        }

        CreateAmountBadge(card.transform, amount);
        spawnedCards.Add(card.gameObject);
    }

    private void ConfigureCardName(CardTemplet card, CardDataSO cardData)
    {
        if (card.cardName == null)
        {
            return;
        }

        GameObject namePlateObject = new("CardNamePlate", typeof(RectTransform),
            typeof(CanvasRenderer), typeof(Image));
        namePlateObject.transform.SetParent(card.transform, false);

        RectTransform namePlateRect = namePlateObject.GetComponent<RectTransform>();
        namePlateRect.anchorMin = new Vector2(0.5f, 1f);
        namePlateRect.anchorMax = new Vector2(0.5f, 1f);
        namePlateRect.pivot = new Vector2(0.5f, 0.5f);
        namePlateRect.anchoredPosition = new Vector2(0f, -78f);
        namePlateRect.sizeDelta = new Vector2(218f, 48f);

        Image namePlateImage = namePlateObject.GetComponent<Image>();
        namePlateImage.sprite = amountBadgeSprite;
        namePlateImage.color = Color.white;
        namePlateImage.raycastTarget = false;

        card.cardName.transform.SetParent(namePlateObject.transform, false);

        RectTransform cardNameRect = card.cardName.rectTransform;
        cardNameRect.anchorMin = Vector2.zero;
        cardNameRect.anchorMax = Vector2.one;
        cardNameRect.pivot = new Vector2(0.5f, 0.5f);
        cardNameRect.anchoredPosition = Vector2.zero;
        cardNameRect.sizeDelta = new Vector2(-18f, -6f);
        cardNameRect.localScale = Vector3.one;

        card.cardName.text = cardData.cardName;
        card.cardName.fontSize = 24f;
        card.cardName.fontStyle = FontStyles.Bold;
        card.cardName.alignment = TextAlignmentOptions.Center;
        card.cardName.color = new Color(0.18f, 0.11f, 0.07f, 1f);
        card.cardName.raycastTarget = false;
    }

    private void CreateAmountBadge(Transform cardTransform, int amount)
    {
        GameObject badgeObject = new("AmountBadge", typeof(RectTransform),
            typeof(CanvasRenderer), typeof(Image));
        badgeObject.transform.SetParent(cardTransform, false);

        RectTransform badgeRect = badgeObject.GetComponent<RectTransform>();
        badgeRect.anchorMin = Vector2.one;
        badgeRect.anchorMax = Vector2.one;
        badgeRect.pivot = Vector2.one;
        badgeRect.anchoredPosition = new Vector2(-8f, -8f);
        badgeRect.sizeDelta = new Vector2(120f, 42f);

        Image badgeImage = badgeObject.GetComponent<Image>();
        badgeImage.sprite = amountBadgeSprite;
        badgeImage.color = Color.white;
        badgeImage.raycastTarget = false;

        GameObject amountTextObject = new("AmountText", typeof(RectTransform),
            typeof(CanvasRenderer), typeof(TextMeshProUGUI));
        amountTextObject.transform.SetParent(badgeObject.transform, false);

        RectTransform amountRect = amountTextObject.GetComponent<RectTransform>();
        amountRect.anchorMin = Vector2.zero;
        amountRect.anchorMax = Vector2.one;
        amountRect.pivot = new Vector2(0.5f, 0.5f);
        amountRect.anchoredPosition = Vector2.zero;
        amountRect.sizeDelta = new Vector2(-10f, -6f);

        TextMeshProUGUI amountText = amountTextObject.GetComponent<TextMeshProUGUI>();
        amountText.font = amountFont;
        amountText.text = string.Concat("x", amount);
        amountText.fontSize = 28f;
        amountText.fontStyle = FontStyles.Bold;
        amountText.alignment = TextAlignmentOptions.Center;
        amountText.color = new Color(0.18f, 0.11f, 0.07f, 1f);
        amountText.raycastTarget = false;
    }

    private void ClearSpawnedCards()
    {
        foreach (GameObject cardObject in spawnedCards)
        {
            if (cardObject == null)
            {
                continue;
            }

            cardObject.SetActive(false);
            Destroy(cardObject);
        }

        spawnedCards.Clear();
    }

    private bool IsMapSceneActive()
    {
        return SceneManager.GetActiveScene().name == mapSceneName;
    }

    private void UpdateMapVisibility(bool isOnMap)
    {
        if (cardCountPanel != null)
        {
            cardCountPanel.SetActive(false);
        }

        if (openHint != null)
        {
            openHint.SetActive(isOnMap);
        }
    }
}
