library(dplyr)

data <- read.csv("raw_ratings.csv")

# Rename multiple columns
# pos : part of speech
data <- data %>%
  filter(current_display == "main") %>%
  transmute(
    id = as.integer(factor(wordlist_ar_word)),
    item = task_name,
    # 0 is "I don't know this word", not a point on the 1-7 scale (the authors'
    # 02_clean_data.Rmd removes it before computing norms). The row is kept with
    # resp missing, so the table still shows the word was presented (#2558).
    resp = ifelse(response == 0, NA, response),
    # When the rating was given, in seconds since 1970 (UTC). A rater could take
    # several quizzes and meet the same word again (control words especially), so
    # id + item + rater repeats; the timestamp tells those ratings apart (#2558).
    date = as.numeric(as.POSIXct(date, format = "%Y-%m-%d %H:%M:%S", tz = "UTC")),
    rt = reaction_time/1000,   #convert ms to s
    cov_frequency = wordlist_relative_frequency,
    cov_num_letters = wordlist_number_of_letters,
    cov_pos =wordlist_pos,
    cov_arabic_word = wordlist_ar_word,
    rater = as.integer(factor(participant_private_id))
) %>%
  # The paper reports two scales, age of acquisition and concreteness. The raw file
  # also holds 906 valence and arousal ratings from 14 raters (a side task, about
  # one rating per word on 15% of the words); they are left out (#2558, #3564).
  # Filtered after `id` and `rater` are made, so those codes do not change.
  filter(item %in% c("aoa", "cnc"))

# A missing resp is written as an empty cell (the uploader reads the text NA in
# resp as a response); missing covariates stay NA as before.
data$resp <- ifelse(is.na(data$resp), "", as.character(data$resp))
write.csv(data, "kalimahnorms_alzahrani_2025.csv", row.names = FALSE)

