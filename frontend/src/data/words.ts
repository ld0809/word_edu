import type { WordEntry } from './types'

export const words: WordEntry[] = [
  {
    id: 'pep-2019-b1-u1-challenge',
    lemma: 'challenge',
    textbook: {
      publisher: '人民教育出版社',
      edition: '2019',
      volume: '普通高中英语 必修第一册',
      unit: 'Unit 1 Teenage Life',
      section: 'Reading and Thinking',
      sourceIds: ['pep-b1-u1-reading'],
    },
    pronunciations: [
      {
        variant: 'UK',
        ipa: '/ˈtʃælɪndʒ/',
        speechLocale: 'en-GB',
        sourceIds: ['oxford-challenge-entry'],
      },
      {
        variant: 'US',
        ipa: '/ˈtʃælɪndʒ/',
        speechLocale: 'en-US',
        sourceIds: ['oxford-challenge-entry'],
      },
    ],
    senses: [
      {
        id: 'challenge-noun',
        partOfSpeech: 'noun',
        partOfSpeechLabel: 'n.',
        definitions: ['挑战', '艰巨任务'],
        sourceIds: ['oxford-challenge-entry'],
        examples: [
          {
            english: 'Learning to manage my time is a real challenge.',
            chinese: '学会管理时间是一项真正的挑战。',
            source: 'original',
          },
        ],
      },
      {
        id: 'challenge-verb',
        partOfSpeech: 'verb',
        partOfSpeechLabel: 'v.',
        definitions: ['向……挑战', '考验'],
        sourceIds: ['oxford-challenge-entry'],
        examples: [
          {
            english: 'This course will challenge you to think independently.',
            chinese: '这门课程将促使你独立思考。',
            source: 'original',
          },
        ],
      },
    ],
    forms: {
      values: {
        base: ['challenge'],
        plural: ['challenges'],
        thirdPersonSingular: ['challenges'],
        pastTense: ['challenged'],
        pastParticiple: ['challenged'],
        presentParticiple: ['challenging'],
      },
      sourceIds: ['oxford-challenge-entry'],
    },
    futureExpressions: [
      {
        form: 'will challenge',
        label: 'will + 动词原形',
        explanation: '用于临时决定、预测或对未来事实的陈述。',
        sourceIds: ['practical-english-usage'],
        example: {
          english: 'The next stage will challenge the whole team.',
          chinese: '下一阶段将考验整个团队。',
          source: 'original',
        },
      },
      {
        form: 'be going to challenge',
        label: 'be going to + 动词原形',
        explanation: '用于已有计划或有迹象表明即将发生的事情。',
        sourceIds: ['practical-english-usage'],
        example: {
          english: 'She is going to challenge herself with a harder course.',
          chinese: '她打算通过一门更难的课程挑战自己。',
          source: 'original',
        },
      },
    ],
    image: {
      src: '/images/challenge-climbing.jpg',
      alt: '一名学生系着安全带攀爬室内岩壁，表现迎接挑战',
      credit: {
        title: 'Female student climbing.JPG',
        author: 'Mricht4',
        license: 'CC BY-SA 3.0',
        licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
        sourceUrl:
          'https://commons.wikimedia.org/wiki/File:Female_student_climbing.JPG',
        modifications: '由原图裁切并转码为 1600×1000 JPEG',
      },
    },
    collocations: [
      {
        phrase: 'face a challenge',
        meaning: '面对挑战',
        sourceIds: ['oxford-challenge-entry'],
      },
      {
        phrase: 'take on a challenge',
        meaning: '接受挑战',
        sourceIds: ['oxford-challenge-entry'],
      },
      {
        phrase: 'meet a challenge',
        meaning: '应对挑战',
        sourceIds: ['oxford-challenge-entry'],
      },
      {
        phrase: 'challenge sb to do sth',
        meaning: '向某人发出做某事的挑战',
        sourceIds: ['oxford-challenge-entry', 'practical-english-usage'],
      },
    ],
    grammarNotes: [
      {
        text: '作名词时为可数名词：a challenge / challenges。',
        sourceIds: ['oxford-challenge-entry'],
      },
      {
        text: '作动词时常用结构：challenge sb to do sth。',
        sourceIds: ['oxford-challenge-entry', 'practical-english-usage'],
      },
    ],
    derivedWords: [
      { word: 'challenging', partOfSpeech: 'adj.', status: 'pending' },
      { word: 'challenger', partOfSpeech: 'n.', status: 'pending' },
    ],
    tags: ['challenge', 'teenage life', '必修一', 'Unit 1'],
    references: [
      {
        id: 'pep-b1-u1-reading',
        type: 'textbook',
        title: '普通高中教科书 英语 必修第一册',
        citation: 'Unit 1 · Reading and Thinking · The Freshman Challenge',
        verificationStatus: 'pending',
        note: '教材位置待以原书复核。',
      },
      {
        id: 'oxford-challenge-entry',
        type: 'dictionary',
        title: "Oxford Advanced Learner's Dictionary",
        citation: 'challenge entry',
        verificationStatus: 'pending',
        note: '音标、释义、词形和搭配待逐项复核。',
      },
      {
        id: 'practical-english-usage',
        type: 'grammar',
        title: 'Practical English Usage',
        citation: 'future forms; verb complementation patterns',
        verificationStatus: 'pending',
        note: '语法说明待逐项复核。',
      },
    ],
    dataStatus: 'sample',
    reviewedAt: null,
  },
]
