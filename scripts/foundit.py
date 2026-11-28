from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import keywords


def founditScraper(countOfApplications):
    if countOfApplications < 1:
        raise ValueError("countOfApplications must be positive.")

    options = Options()
    options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    try:
        return _scrape_with_driver(driver, countOfApplications)
    finally:
        driver.quit()


def _scrape_with_driver(driver, countOfApplications):
    links = []
    seen_links = set()
    start = 1
    wait = WebDriverWait(driver, 15)

    while len(links) < countOfApplications:
        driver.get(
            "https://www.foundit.com.ph/search/data-jobs"
            f"?start={start}&limit={countOfApplications}"
            "&query=data&queryDerived=true"
        )
        job_links = wait.until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "a[href*='/job/']")
            )
        )
        page_links = []
        for job in job_links:
            href = job.get_attribute("href")
            if href:
                page_links.append(href)
        new_links = [link for link in page_links if link not in seen_links]
        if not new_links:
            break

        for link in new_links:
            if len(links) >= countOfApplications:
                break
            seen_links.add(link)
            links.append(link)
        start += len(page_links)

    jobs = []
    for link in links:
        driver.get(link)
        title_element = wait.until(
            EC.presence_of_element_located((By.ID, "jdPageTitle"))
        )
        location_element = wait.until(
            EC.presence_of_element_located((By.ID, "jdPageJobLocation"))
        )
        description_element = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div[class *= 'break-words text-[13px] leading-6']")
            )
        )
        more_info = driver.find_elements(
            By.CSS_SELECTOR, ".text-content-primary.cursor-pointer"
        )

        title = title_element.text
        description = description_element.text
        job_type = more_info[3].text if len(more_info) > 3 else ""

        jobs.append(
            {
                "title": keywords.comparison(title, keywords.jobTitles),
                "work_type": job_type,
                "location": location_element.text,
                "description": description,
                "skills": keywords.comparison(description, keywords.skills),
                "qualifications": keywords.comparison(
                    description, keywords.qualifications
                ),
                "seniority_level": keywords.comparison(
                    f"{title} {description}", keywords.Seniority_Level
                )[0],
                "work_setup": keywords.comparison(
                    f"{title} {description}", keywords.Work_Setup
                )[0],
                "link": link,
            }
        )
    return jobs