from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import keywords


def jobStreetScraper(countOfApplications):
    if countOfApplications < 1:
        raise ValueError("countOfApplications must be positive.")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=options)
    try:
        return _scrape_with_driver(driver, countOfApplications)
    finally:
        driver.quit()


def _scrape_with_driver(driver, countOfApplications):
    links = []
    seen_links = set()
    page_count = 1

    while len(links) < countOfApplications:
        driver.get(f"https://ph.jobstreet.com/data-jobs?page={page_count}")
        wait = WebDriverWait(driver, 15)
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
        page_count += 1

    jobs = []
    wait = WebDriverWait(driver, 15)
    for link in links:
        driver.get(link)

        title_element = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "h1[data-automation='job-detail-title']")
            )
        )
        location_element = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-automation='job-detail-location'] a")
            )
        )
        work_type_element = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-automation='job-detail-work-type'] a")
            )
        )
        description_element = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-automation='jobAdDetails']")
            )
        )

        title = title_element.text
        location = location_element.text
        work_type = work_type_element.text
        description = description_element.text

        jobs.append(
            {
                "title": keywords.comparison(title, keywords.jobTitles),
                "work_type": work_type,
                "location": location,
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