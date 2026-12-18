def ats_score(resume_text):

    keywords = [
        "python",
        "flask",
        "sql",
        "html",
        "css",
        "javascript",
        "machine learning"
    ]

    score = 0

    found = []

    for word in keywords:

        if word.lower() in resume_text.lower():
            score += 100 / len(keywords)
            found.append(word)

    return round(score), found