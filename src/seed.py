"""Baseline Hindi, English, and mixed complaint corpus for PAYRAKHSHAK."""

from __future__ import annotations


def build_seed() -> list[dict]:
    rows: list[dict] = []

    def add(date: str, theme: str, text: str) -> None:
        rows.append(
            {
                "date": date,
                "theme_hint": theme,
                "text": " ".join(text.split()),
                "origin": "intake",
            }
        )

    add(
        "2026-11-20",
        "kyc",
        """
        Someone from SBI called this morning and said my KYC had expired.
        I installed SBI KYC Verify and read out an OTP. Rs 25,000 moved to
        kycdesk.help@ybl. The caller used 9800000099. The page was
        https://sbi-kyc-help.example/update.
        """,
    )
    add(
        "2026-11-21",
        "kyc",
        """
        A recorded message said the KYC file would expire by tonight unless
        I shared the OTP from SBI KYC Verify. Rs 8,000 went to
        kycdesk.help@ybl. Caller 9800000099. Link
        https://sbi-kyc-help.example/update.
        """,
    )
    add(
        "2026-11-22",
        "kyc",
        """
        The officer on 9811100001 insisted the KYC had expired and asked me
        to open SBI KYC Verify. After the OTP, Rs 15,000 was transferred to
        kycdesk.help@ybl. Site https://sbi-kyc-help.example/update.
        """,
    )
    add(
        "2026-11-23",
        "kyc",
        """
        सुबह एसबीआई की तरफ से कॉल आया कि केवाईसी एक्सपायर हो गई है।
        ओटीपी पढ़वाया और 22000 रुपये UPI kycdesk.help@ybl पर निकल गए।
        नंबर 9811100001 था।
        """,
    )
    add(
        "2026-11-24",
        "kyc",
        """
        शाम को फिर कॉल आया। केवाईसी एक्सपायर होने की बात कहकर ओटीपी मांगा
        गया। 12000 रुपये UPI kycdesk.help@ybl पर चले गए। नंबर 9811100002 था।
        """,
    )
    add(
        "2026-11-26",
        "kyc",
        """
        घर बैठे कॉल सुनी कि केवाईसी एक्सपायर है। ओटीपी देते ही 9000 रुपये
        UPI kycdesk.help@ybl पर निकल गए। फोन 9811100002 था।
        """,
    )
    add(
        "2026-11-28",
        "kyc",
        """
        HDFC KYC Update told me the KYC would expire unless the OTP was
        entered. एचडीएफसी वाले ने केवाईसी एक्सपायर बताकर ओटीपी लिया।
        Rs 18,000 to hdfc.verify.desk@okhdfcbank from 9811100001.
        https://sbi-kyc-help.example/update
        """,
    )
    add(
        "2026-11-29",
        "kyc",
        """
        I opened HDFC KYC Update because a caller said my KYC had expired
        and the OTP would confirm it. कॉल करने वाले ने केवाईसी एक्सपायर
        कहा और ओटीपी मांगा। Rs 14,000 to hdfc.verify.desk@okhdfcbank.
        9811100002. https://sbi-kyc-help.example/update
        """,
    )

    add(
        "2026-11-26",
        "loan",
        """
        Easy Loan Approval asked for a processing fee before the personal
        loan would move. I paid Rs 7,500 to loanfee.proc@okaxis. Caller
        9800000099. Page https://easy-loan-fee.example/pay.
        """,
    )
    add(
        "2026-11-27",
        "loan",
        """
        The agent said the processing fee was the last step on Easy Loan
        Approval. Rs 11,000 went to loanfee.proc@okaxis from phone
        9800000099. Website https://easy-loan-fee.example/pay.
        """,
    )
    add(
        "2026-11-27",
        "loan",
        """
        A salary-loan pitch on Easy Loan Approval demanded the processing
        fee upfront. Rs 6,400 reached loanfee.proc@okaxis. Number
        9822200003. Link https://easy-loan-fee.example/pay.
        """,
    )
    add(
        "2026-11-28",
        "loan",
        """
        घर पर कॉल आया कि लोन तभी मिलेगा जब प्रोसेसिंग फीस पहले दे दूं।
        5000 रुपये UPI loanfee.proc@okaxis पर भेज दिए। नंबर 9822200003 था।
        """,
    )
    add(
        "2026-11-28",
        "loan",
        """
        दफ्तर के बाद कॉल सुनी। लोन मंजूर बताकर प्रोसेसिंग फीस मांगी गई।
        6400 रुपये UPI loanfee.proc@okaxis चले गए। फोन 9822200003।
        """,
    )
    add(
        "2026-11-29",
        "loan",
        """
        रिश्तेदार के नाम पर लोन का वादा था। प्रोसेसिंग फीस के तौर पर
        4200 रुपये UPI loanfee.proc@okaxis मांग लिए। नंबर 9822200003 रहा।
        """,
    )
    add(
        "2026-11-29",
        "loan",
        """
        Easy Loan Approval was closed after the processing fee. ऐप बंद
        होने से पहले लोन की प्रोसेसिंग फीस ले ली गई। Rs 9,200 to
        instantloan.pay@paytm. 9822200003.
        https://easy-loan-fee.example/pay
        """,
    )
    add(
        "2026-11-30",
        "loan",
        """
        I paid the processing fee inside Easy Loan Approval and the loan
        never came. लोन की प्रोसेसिंग फीस कट गई। Rs 13,500 to
        instantloan.pay@paytm. https://easy-loan-fee.example/pay.
        9822200003.
        """,
    )

    add(
        "2026-10-14",
        "investment",
        """
        A channel promised daily profit and asked me to fund a trading
        account. Stock Profit Pro showed an investment balance I could not
        withdraw. Rs 30,000 went to refund.desk@ybl. Phone 9833300004.
        https://stock-profit-pro.example/join
        """,
    )
    add(
        "2026-10-16",
        "investment",
        """
        Stock Profit Pro kept adding profit on screen while the trading
        group asked for a larger investment. Rs 22,000 to
        tradeprofit.pay@ibl. 9833300004.
        https://stock-profit-pro.example/join
        """,
    )
    add(
        "2026-10-18",
        "investment",
        """
        The trading coach said the investment would double. Profit on
        Stock Profit Pro disappeared after Rs 16,500 moved to
        tradeprofit.pay@ibl. Caller 9833300004. Site
        https://stock-profit-pro.example/join
        """,
    )
    add(
        "2026-10-21",
        "investment",
        """
        सुबह ग्रुप में ट्रेडिंग का वादा था। मुनाफा स्क्रीन पर दिखा और
        इन्वेस्टमेंट बढ़ाने को कहा। 15000 रुपये UPI tradeprofit.pay@ibl
        पर चले गए। नंबर 9833300004।
        """,
    )
    add(
        "2026-11-25",
        "investment",
        """
        ऑफिस के बाद कॉल आया। ट्रेडिंग में मुनाफा बताकर और इन्वेस्टमेंट
        मांगी गई। 8000 रुपये UPI tradeprofit.pay@ibl निकल गए।
        फोन 9833300004।
        """,
    )
    add(
        "2026-11-27",
        "investment",
        """
        रात को संदेश आया कि ट्रेडिंग से मुनाफा तैयार है। इन्वेस्टमेंट के
        नाम पर 11000 रुपये UPI sebi.desk@ybl मांग लिए। नंबर 9833300004 था।
        """,
    )
    add(
        "2026-11-28",
        "investment",
        """
        Stock Profit Pro asked for one more investment so the trading
        profit could be released. ऐप ने ट्रेडिंग का मुनाफा दिखाने के बाद
        इन्वेस्टमेंट और मांगी। Rs 19,000 to sebi.desk@ybl. 9833300004.
        https://stock-profit-pro.example/join
        """,
    )
    add(
        "2026-11-29",
        "investment",
        """
        The trading screen showed profit, then Stock Profit Pro locked
        the investment. ट्रेडिंग स्क्रीन पर मुनाफा दिखा और फिर
        इन्वेस्टमेंट अटक गई। Rs 27,000 to tradeprofit.pay@ibl.
        https://stock-profit-pro.example/join. 9833300004.
        """,
    )

    add(
        "2026-10-02",
        "delivery",
        """
        Amazon Delivery Failed said the parcel would return to the warehouse
        unless I confirmed the doorstep. Rs 4,500 went to refund.desk@ybl.
        Phone 9844400005. https://amz-delivery-update.example/track
        """,
    )
    add(
        "2026-10-04",
        "delivery",
        """
        A courier SMS carried Amazon Delivery Failed and a parcel hold.
        Rs 3,200 to refund.desk@ybl. 9844400005.
        https://amz-delivery-update.example/track
        """,
    )
    add(
        "2026-10-05",
        "delivery",
        """
        The delivery rider never came. Amazon Delivery Failed asked me to
        release the parcel with Rs 2,750 to refund.desk@ybl. Number
        9844400005. Page https://amz-delivery-update.example/track
        """,
    )
    add(
        "2026-10-06",
        "delivery",
        """
        डिलीवरी वाले पार्सल को रोक दिया गया कहकर कॉल आया। 1800 रुपये
        UPI refund.desk@ybl पर चले गए। नंबर 9844400005 था।
        """,
    )
    add(
        "2026-10-08",
        "delivery",
        """
        दोपहर को संदेश मिला कि डिलीवरी रुकी है और पार्सल वापस जाएगा।
        2400 रुपये UPI parcel.support@oksbi निकल गए। फोन 9844400005।
        """,
    )
    add(
        "2026-10-09",
        "delivery",
        """
        गली में कॉल सुनी। डिलीवरी फेल बताकर पार्सल छोड़ने के पैसे मांगे।
        2100 रुपये UPI parcel.support@oksbi पर गए। नंबर 9844400005।
        """,
    )
    add(
        "2026-10-10",
        "delivery",
        """
        Amazon Delivery Failed sent a parcel alert. डिलीवरी रुकने और
        पार्सल लौटने की बात थी। Rs 5,600 to parcel.support@oksbi.
        9844400005. https://amz-delivery-update.example/track
        """,
    )
    add(
        "2026-10-12",
        "delivery",
        """
        I clicked Amazon Delivery Failed after a parcel notice. The
        delivery page took Rs 6,100 to parcel.support@oksbi. Caller
        9844400005. https://amz-delivery-update.example/track
        """,
    )

    add(
        "2026-11-12",
        "noise",
        """
        The electricity office corrected a bill and handed me receipt
        E-4421. I did not transfer anything. Phone 9711100001.
        """,
    )
    add(
        "2026-11-15",
        "noise",
        """
        The library desk asked me to renew a reader card before the winter
        break. I signed the slip there. Phone 9722200002.
        """,
    )
    add(
        "2026-11-18",
        "noise",
        """
        Metro staff replaced a damaged travel card at the window. No one
        asked me to move funds. Phone 9733300003.
        """,
    )
    add(
        "2026-11-21",
        "noise",
        """
        The municipal counter gave me a file number for a name correction
        on the water slip. Phone 9744400004.
        """,
    )

    citizen_indices = {1, 2, 9, 17}
    return [
        {
            "id": f"CMP-{index:04d}",
            **row,
            **({"submitted_by": "citizen", "origin": "portal"} if index in citizen_indices else {}),
        }
        for index, row in enumerate(rows, start=1)
    ]
