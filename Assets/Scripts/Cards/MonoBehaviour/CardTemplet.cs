using UnityEngine;
using UnityEngine.UI;
using TMPro;
using UnityEngine.EventSystems;
using DG.Tweening;
public class CardTemplet : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
{
    [Header("UI组件")]
    public Image cardImage;
    public TextMeshProUGUI cardName;
    public TextMeshProUGUI cardDescription;
    public TextMeshProUGUI cardAttack;
    public TextMeshProUGUI cardTypeText;
    public Button cardButton;
    public CardDataSO currentCardData;

    [Header("卡牌描述")]
    public Image cardDescriptionBackground;
    public float descriptionFadeDuration = 0.2f;
    private Sequence descriptionSequence;

    public void InitCard(CardDataSO _cardData)
    {
        cardButton.interactable = true;
        cardImage.sprite = _cardData.cardImage;
        cardName.text = _cardData.cardName;
        cardTypeText.text = _cardData.cardType.ToString();
        cardAttack.text = _cardData.Attack.ToString();
        cardAttack.color = new Color(0.07f, 0.08f, 0.12f, 1f);
        cardDescription.text = _cardData.description;
        currentCardData = _cardData;
        HideCardDescription(true);
    }

    public void OnCardClicked()
    {
        HideCardDescription(true);
        // Debug.Log("OnCardClicked: " + currentCardData.cardName);
        cardButton.interactable = false;
        //先查看是否是奖励房间，如果是，则调用RewardRoomPanel的OnCardClicked方法
        if(GetComponentInParent<RewardRoomPanel>() != null)
        {
            GetComponentInParent<RewardRoomPanel>().OnRewardSelected(gameObject);
        }
        else
        {
            GetComponentInParent<PickCardPanel>().OnCardClicked(cardButton, currentCardData);
        }
    }

    #region 卡牌描述
    public void OnPointerEnter(PointerEventData eventData)
    {
        ShowCardDescription();
    }

    public void OnPointerExit(PointerEventData eventData)
    {
        HideCardDescription();
    }

    private void ShowCardDescription()
    {
        if(cardDescription == null) return;
        descriptionSequence?.Kill();
        descriptionSequence = DOTween.Sequence();
        descriptionSequence.Join(DOTween.To(() => cardDescription.alpha,
            _alpha => cardDescription.alpha = _alpha, 1f, descriptionFadeDuration));
        if(cardDescriptionBackground != null)
        {
            descriptionSequence.Join(cardDescriptionBackground.DOFade(0.92f, descriptionFadeDuration));
        }
        descriptionSequence.SetUpdate(true);
        descriptionSequence.Play();
    }

    private void HideCardDescription(bool _immediately = false)
    {
        descriptionSequence?.Kill();
        if(cardDescription == null) return;
        if(_immediately)
        {
            cardDescription.alpha = 0f;
            if(cardDescriptionBackground != null)
            {
                Color backgroundColor = cardDescriptionBackground.color;
                backgroundColor.a = 0f;
                cardDescriptionBackground.color = backgroundColor;
            }
            return;
        }

        descriptionSequence = DOTween.Sequence();
        descriptionSequence.Join(DOTween.To(() => cardDescription.alpha,
            _alpha => cardDescription.alpha = _alpha, 0f, descriptionFadeDuration));
        if(cardDescriptionBackground != null)
        {
            descriptionSequence.Join(cardDescriptionBackground.DOFade(0f, descriptionFadeDuration));
        }
        descriptionSequence.SetUpdate(true);
        descriptionSequence.Play();
    }

    private void OnDisable()
    {
        HideCardDescription(true);
    }
    #endregion
}
