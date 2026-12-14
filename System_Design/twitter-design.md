# Twitter System Design: Real-time Microblogging Platform

Twitter is a global real-time microblogging platform where users share short messages called "tweets" with their followers. This document provides a comprehensive system design for building a Twitter-like platform that handles real-time tweet distribution, trending topics, massive scale timeline generation, and global content discovery.

## 🎯 Requirements & Scale

### Functional Requirements
- **Tweet Management**: Post, edit, delete tweets (280 character limit)
- **Timeline Generation**: Home timeline, user timeline, real-time updates
- **Follow System**: Follow/unfollow users, follower/following lists
- **Real-time Features**: Live tweet streaming, real-time notifications
- **Content Discovery**: Trending topics, hashtags, search functionality
- **Engagement**: Like, retweet, reply, quote tweet functionality
- **Media Support**: Images, videos, GIFs in tweets
- **Direct Messaging**: Private messaging between users
- **Trending & Analytics**: Trending topics, tweet analytics

### Non-Functional Requirements
- **Scale**: 500M+ users, 200M+ daily active users
- **Availability**: 99.99% uptime (critical real-time platform)
- **Consistency**: Eventual consistency for timelines, strong consistency for tweets
- **Performance**: <100ms for tweet posting, <200ms for timeline loading
- **Real-time**: <1s for tweet propagation to followers

### Scale Estimations
```
Users: 500M total, 200M DAU
- Tweets: 200M DAU × 2 tweets/day = 400M tweets/day (4,630 tweets/sec)
- Timeline reads: 200M DAU × 300 timeline loads/day = 60B reads/day
- Follows: 200M DAU × 0.1 follows/day = 20M follows/day
- Likes/Retweets: 200M DAU × 10 interactions/day = 2B interactions/day

Storage:
- Tweets: 400M/day × 280 chars × 365 = 40TB/year (text only)
- Media: 400M/day × 30% × 2MB × 365 = 88PB/year
- User profiles: 500M × 2KB = 1TB
- Social graph: 500M users × 200 follows avg × 16 bytes = 1.6TB
- Total: ~90PB/year
```

## 🏗️ High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web Application]
        MOBILE[Mobile Apps]
        API_CLIENT[Third-party Clients]
    end
    
    subgraph "CDN & Edge"
        CDN[Global CDN]
        EDGE_CACHE[Edge Cache]
        MEDIA_CDN[Media CDN]
    end
    
    subgraph "Load Balancing"
        LB[Global Load Balancer]
        REGIONAL_LB[Regional Load Balancers]
        API_GATEWAY[API Gateway]
    end
    
    subgraph "Core Services"
        TWEET_SERVICE[Tweet Service]
        TIMELINE_SERVICE[Timeline Service]
        USER_SERVICE[User Service]
        FOLLOW_SERVICE[Follow Service]
        NOTIFICATION_SERVICE[Notification Service]
        SEARCH_SERVICE[Search Service]
        TRENDING_SERVICE[Trending Service]
        MEDIA_SERVICE[Media Service]
    end
    
    subgraph "Real-time Systems"
        TWEET_INGESTION[Tweet Ingestion]
        FANOUT_SERVICE[Fanout Service]
        REAL_TIME_PROCESSOR[Real-time Processor]
        PUSH_NOTIFICATION[Push Notification]
        WEBSOCKET_SERVICE[WebSocket Service]
    end
    
    subgraph "Data Processing"
        TIMELINE_GENERATOR[Timeline Generator]
        TRENDING_ANALYZER[Trending Analyzer]
        ML_RECOMMENDER[ML Recommender]
        ANALYTICS_PIPELINE[Analytics Pipeline]
    end
    
    subgraph "Data Storage"
        TWEET_DB[(Tweet Database)]
        USER_DB[(User Database)]
        GRAPH_DB[(Social Graph)]
        TIMELINE_CACHE[(Timeline Cache)]
        SEARCH_INDEX[(Search Index)]
        TRENDING_CACHE[(Trending Cache)]
        MEDIA_STORAGE[(Media Storage)]
        ANALYTICS_DB[(Analytics DB)]
    end
    
    subgraph "External Services"
        EMAIL_SERVICE[Email Service]
        SMS_SERVICE[SMS Service]
        MONITORING[Monitoring]
        METRICS[Metrics Platform]
    end
    
    WEB --> CDN
    MOBILE --> CDN
    API_CLIENT --> CDN
    
    CDN --> EDGE_CACHE
    EDGE_CACHE --> MEDIA_CDN
    CDN --> LB
    
    LB --> REGIONAL_LB
    REGIONAL_LB --> API_GATEWAY
    
    API_GATEWAY --> TWEET_SERVICE
    TWEET_SERVICE --> TIMELINE_SERVICE
    TIMELINE_SERVICE --> USER_SERVICE
    USER_SERVICE --> FOLLOW_SERVICE
    FOLLOW_SERVICE --> NOTIFICATION_SERVICE
    NOTIFICATION_SERVICE --> SEARCH_SERVICE
    SEARCH_SERVICE --> TRENDING_SERVICE
    TRENDING_SERVICE --> MEDIA_SERVICE
    
    TWEET_SERVICE --> TWEET_INGESTION
    TWEET_INGESTION --> FANOUT_SERVICE
    FANOUT_SERVICE --> REAL_TIME_PROCESSOR
    REAL_TIME_PROCESSOR --> PUSH_NOTIFICATION
    PUSH_NOTIFICATION --> WEBSOCKET_SERVICE
    
    TIMELINE_SERVICE --> TIMELINE_GENERATOR
    TRENDING_SERVICE --> TRENDING_ANALYZER
    SEARCH_SERVICE --> ML_RECOMMENDER
    USER_SERVICE --> ANALYTICS_PIPELINE
    
    TWEET_SERVICE --> TWEET_DB
    USER_SERVICE --> USER_DB
    FOLLOW_SERVICE --> GRAPH_DB
    TIMELINE_SERVICE --> TIMELINE_CACHE
    SEARCH_SERVICE --> SEARCH_INDEX
    TRENDING_SERVICE --> TRENDING_CACHE
    MEDIA_SERVICE --> MEDIA_STORAGE
    ANALYTICS_PIPELINE --> ANALYTICS_DB
    
    NOTIFICATION_SERVICE --> EMAIL_SERVICE
    NOTIFICATION_SERVICE --> SMS_SERVICE
    ANALYTICS_PIPELINE --> MONITORING
    ANALYTICS_PIPELINE --> METRICS
    
    style TWEET_SERVICE fill:#ff9999
    style TIMELINE_SERVICE fill:#99ff99
    style FANOUT_SERVICE fill:#9999ff
```

## 🔧 Core Components Design

### Tweet Service Architecture
```mermaid
graph TB
    subgraph "Tweet Service"
        TWEET_API[Tweet API]
        TWEET_VALIDATOR[Tweet Validator]
        TWEET_PROCESSOR[Tweet Processor]
        MEDIA_HANDLER[Media Handler]
        ENGAGEMENT_TRACKER[Engagement Tracker]
    end
    
    subgraph "Tweet Storage"
        TWEET_SHARD_1[(Tweet Shard 1)]
        TWEET_SHARD_2[(Tweet Shard 2)]
        TWEET_SHARD_N[(Tweet Shard N)]
        MEDIA_STORAGE[(Media Storage)]
        ENGAGEMENT_DB[(Engagement DB)]
    end
    
    subgraph "Processing Pipeline"
        CONTENT_FILTER[Content Filter]
        SPAM_DETECTOR[Spam Detector]
        SENTIMENT_ANALYZER[Sentiment Analyzer]
        HASHTAG_EXTRACTOR[Hashtag Extractor]
        MENTION_PROCESSOR[Mention Processor]
    end
    
    TWEET_API --> TWEET_VALIDATOR
    TWEET_VALIDATOR --> TWEET_PROCESSOR
    TWEET_PROCESSOR --> MEDIA_HANDLER
    MEDIA_HANDLER --> ENGAGEMENT_TRACKER
    
    TWEET_PROCESSOR --> TWEET_SHARD_1
    TWEET_PROCESSOR --> TWEET_SHARD_2
    TWEET_PROCESSOR --> TWEET_SHARD_N
    MEDIA_HANDLER --> MEDIA_STORAGE
    ENGAGEMENT_TRACKER --> ENGAGEMENT_DB
    
    TWEET_VALIDATOR --> CONTENT_FILTER
    CONTENT_FILTER --> SPAM_DETECTOR
    SPAM_DETECTOR --> SENTIMENT_ANALYZER
    SENTIMENT_ANALYZER --> HASHTAG_EXTRACTOR
    HASHTAG_EXTRACTOR --> MENTION_PROCESSOR
    
    MENTION_PROCESSOR --> TWEET_PROCESSOR
```

### Timeline Service Architecture
```mermaid
graph TB
    subgraph "Timeline Service"
        TIMELINE_API[Timeline API]
        HOME_TIMELINE[Home Timeline]
        USER_TIMELINE[User Timeline]
        TIMELINE_MIXER[Timeline Mixer]
        RANKING_ENGINE[Ranking Engine]
    end
    
    subgraph "Timeline Generation"
        PULL_TIMELINE[Pull Timeline]
        PUSH_TIMELINE[Push Timeline]
        HYBRID_TIMELINE[Hybrid Timeline]
        TIMELINE_CACHE[(Timeline Cache)]
    end
    
    subgraph "Content Sources"
        FOLLOWING_TWEETS[Following Tweets]
        PROMOTED_CONTENT[Promoted Content]
        TRENDING_INJECT[Trending Injection]
        RECOMMENDATION_INJECT[Recommendation Injection]
    end
    
    TIMELINE_API --> HOME_TIMELINE
    TIMELINE_API --> USER_TIMELINE
    HOME_TIMELINE --> TIMELINE_MIXER
    USER_TIMELINE --> TIMELINE_MIXER
    TIMELINE_MIXER --> RANKING_ENGINE
    
    TIMELINE_MIXER --> PULL_TIMELINE
    TIMELINE_MIXER --> PUSH_TIMELINE
    RANKING_ENGINE --> HYBRID_TIMELINE
    HYBRID_TIMELINE --> TIMELINE_CACHE
    
    PULL_TIMELINE --> FOLLOWING_TWEETS
    PUSH_TIMELINE --> PROMOTED_CONTENT
    HYBRID_TIMELINE --> TRENDING_INJECT
    RANKING_ENGINE --> RECOMMENDATION_INJECT
```

### Fanout Service Architecture
```mermaid
graph TB
    subgraph "Fanout Service"
        FANOUT_COORDINATOR[Fanout Coordinator]
        CELEBRITY_HANDLER[Celebrity Handler]
        REGULAR_USER_HANDLER[Regular User Handler]
        FANOUT_WORKER_POOL[Fanout Worker Pool]
    end
    
    subgraph "Fanout Strategies"
        PUSH_FANOUT[Push Fanout]
        PULL_FANOUT[Pull Fanout]
        HYBRID_FANOUT[Hybrid Fanout]
    end
    
    subgraph "Storage & Queues"
        FANOUT_QUEUE[(Fanout Queue)]
        USER_TIMELINE_CACHE[(User Timeline Cache)]
        FOLLOWER_GRAPH[(Follower Graph)]
        TWEET_METADATA[(Tweet Metadata)]
    end
    
    FANOUT_COORDINATOR --> CELEBRITY_HANDLER
    FANOUT_COORDINATOR --> REGULAR_USER_HANDLER
    CELEBRITY_HANDLER --> FANOUT_WORKER_POOL
    REGULAR_USER_HANDLER --> FANOUT_WORKER_POOL
    
    REGULAR_USER_HANDLER --> PUSH_FANOUT
    CELEBRITY_HANDLER --> PULL_FANOUT
    FANOUT_COORDINATOR --> HYBRID_FANOUT
    
    FANOUT_WORKER_POOL --> FANOUT_QUEUE
    PUSH_FANOUT --> USER_TIMELINE_CACHE
    PULL_FANOUT --> FOLLOWER_GRAPH
    HYBRID_FANOUT --> TWEET_METADATA
```

## 💾 Database Design

### Tweet Schema
```sql
-- Tweets table (sharded by tweet_id)
CREATE TABLE tweets (
    tweet_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    content VARCHAR(280) NOT NULL,
    tweet_type ENUM('original', 'retweet', 'reply', 'quote') DEFAULT 'original',
    parent_tweet_id BIGINT NULL, -- for replies and quotes
    retweeted_tweet_id BIGINT NULL, -- for retweets
    media_urls JSON,
    hashtags JSON,
    mentions JSON,
    like_count INT DEFAULT 0,
    retweet_count INT DEFAULT 0,
    reply_count INT DEFAULT 0,
    quote_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN DEFAULT FALSE,
    is_sensitive BOOLEAN DEFAULT FALSE,
    language VARCHAR(10),
    source VARCHAR(100), -- client app
    geo_location POINT,
    INDEX idx_user_tweets (user_id, created_at DESC),
    INDEX idx_parent_tweet (parent_tweet_id),
    INDEX idx_retweeted_tweet (retweeted_tweet_id),
    INDEX idx_created_at (created_at DESC),
    INDEX idx_hashtags ((CAST(hashtags AS CHAR(1000) ARRAY))),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- Tweet engagement tracking
CREATE TABLE tweet_engagement (
    engagement_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    tweet_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    engagement_type ENUM('like', 'retweet', 'reply', 'quote', 'view') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tweet_id) REFERENCES tweets(tweet_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    UNIQUE KEY unique_engagement (tweet_id, user_id, engagement_type),
    INDEX idx_tweet_engagement (tweet_id, engagement_type),
    INDEX idx_user_engagement (user_id, created_at DESC)
);

-- Tweet metrics (aggregated)
CREATE TABLE tweet_metrics (
    tweet_id BIGINT PRIMARY KEY,
    impression_count BIGINT DEFAULT 0,
    engagement_count BIGINT DEFAULT 0,
    click_count BIGINT DEFAULT 0,
    profile_click_count BIGINT DEFAULT 0,
    url_click_count BIGINT DEFAULT 0,
    hashtag_click_count BIGINT DEFAULT 0,
    engagement_rate DECIMAL(5,4) DEFAULT 0.0000,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tweet_id) REFERENCES tweets(tweet_id),
    INDEX idx_engagement_rate (engagement_rate DESC),
    INDEX idx_impression_count (impression_count DESC)
);
```

### User & Follow Schema
```sql
-- Users table
CREATE TABLE users (
    user_id BIGINT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    bio VARCHAR(160),
    profile_image_url VARCHAR(500),
    banner_image_url VARCHAR(500),
    location VARCHAR(100),
    website VARCHAR(200),
    follower_count INT DEFAULT 0,
    following_count INT DEFAULT 0,
    tweet_count INT DEFAULT 0,
    like_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_verified BOOLEAN DEFAULT FALSE,
    is_protected BOOLEAN DEFAULT FALSE,
    is_suspended BOOLEAN DEFAULT FALSE,
    language VARCHAR(10) DEFAULT 'en',
    timezone VARCHAR(50),
    INDEX idx_username (username),
    INDEX idx_email (email),
    INDEX idx_follower_count (follower_count DESC),
    INDEX idx_created_at (created_at)
);

-- Follow relationships (sharded by follower_id)
CREATE TABLE follows (
    follow_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    follower_id BIGINT NOT NULL,
    following_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (follower_id) REFERENCES users(user_id),
    FOREIGN KEY (following_id) REFERENCES users(user_id),
    UNIQUE KEY unique_follow (follower_id, following_id),
    INDEX idx_follower (follower_id),
    INDEX idx_following (following_id),
    INDEX idx_created_at (created_at DESC)
);

-- Timeline cache (Redis structure representation)
-- Key: timeline:{user_id}:{timeline_type}
-- Value: List of tweet_ids with metadata
CREATE TABLE timeline_cache (
    cache_key VARCHAR(200) PRIMARY KEY,
    tweet_ids JSON NOT NULL,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ttl INT DEFAULT 3600,
    INDEX idx_last_updated (last_updated)
);
```

### Trending & Search Schema
```sql
-- Hashtag tracking
CREATE TABLE hashtags (
    hashtag_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    hashtag VARCHAR(100) UNIQUE NOT NULL,
    tweet_count BIGINT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_hashtag (hashtag),
    INDEX idx_tweet_count (tweet_count DESC)
);

-- Trending topics
CREATE TABLE trending_topics (
    trending_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    hashtag_id BIGINT NOT NULL,
    region VARCHAR(10) DEFAULT 'global', -- country code or 'global'
    tweet_count_1h BIGINT DEFAULT 0,
    tweet_count_24h BIGINT DEFAULT 0,
    trend_score DECIMAL(10,4) DEFAULT 0.0000,
    rank_position INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (hashtag_id) REFERENCES hashtags(hashtag_id),
    INDEX idx_region_rank (region, rank_position),
    INDEX idx_trend_score (trend_score DESC),
    INDEX idx_updated_at (updated_at DESC)
);

-- Search index (Elasticsearch representation)
-- This would be stored in Elasticsearch, shown here for reference
CREATE TABLE search_tweets (
    tweet_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    username VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    hashtags JSON,
    mentions JSON,
    created_at TIMESTAMP NOT NULL,
    engagement_score DECIMAL(10,4) DEFAULT 0.0000,
    language VARCHAR(10),
    location POINT,
    FULLTEXT INDEX idx_content (content),
    INDEX idx_hashtags ((CAST(hashtags AS CHAR(1000) ARRAY))),
    INDEX idx_engagement_score (engagement_score DESC),
    INDEX idx_created_at (created_at DESC)
);
```

## 🔄 Core Algorithms

### Timeline Generation Algorithm
```python
class TwitterTimelineGenerator:
    def __init__(self):
        self.cache = Redis()
        self.db = DatabaseManager()
        self.fanout_threshold = 1000000  # 1M followers
        
    def generate_home_timeline(self, user_id, limit=20, max_age_hours=24):
        """
        Generate personalized home timeline using hybrid approach
        """
        # Ranked result cache (a string key, separate from the timeline:home list)
        timeline_key = f"timeline:ranked:{user_id}"
        
        # Check cache first
        cached = self.cache.get(timeline_key)
        cached_timeline = json.loads(cached) if cached else None
        if cached_timeline and len(cached_timeline) >= limit:
            return cached_timeline[:limit]
        
        # Get user's following list
        following_list = self.get_following_list(user_id)
        
        # Separate celebrities from regular users
        celebrities, regular_users = self.classify_users_by_followers(following_list)
        
        # Generate timeline using hybrid approach
        timeline_tweets = []
        
        # 1. Get tweets from regular users (push fanout)
        regular_tweets = self.get_push_fanout_tweets(
            user_id, regular_users, limit * 2, max_age_hours
        )
        timeline_tweets.extend(regular_tweets)
        
        # 2. Get tweets from celebrities (pull fanout)
        celebrity_tweets = self.get_pull_fanout_tweets(
            celebrities, limit, max_age_hours
        )
        timeline_tweets.extend(celebrity_tweets)
        
        # 3. Merge and rank tweets
        merged_timeline = self.merge_and_rank_tweets(
            timeline_tweets, user_id, limit
        )
        
        # 4. Inject promoted content and recommendations
        final_timeline = self.inject_additional_content(
            merged_timeline, user_id, limit
        )
        
        # Cache the result
        self.cache.setex(timeline_key, 300, json.dumps(final_timeline, default=str))  # 5 min cache
        
        return final_timeline[:limit]
    
    def get_push_fanout_tweets(self, user_id, following_users, limit, max_age_hours):
        """
        Get tweets that fanout-on-write already pushed into this user's timeline
        """
        tweets = []
        
        # Read the pre-computed home timeline list filled by TwitterFanoutService
        timeline_key = f"timeline:home:{user_id}"
        timeline_entries = self.cache.lrange(timeline_key, 0, limit - 1)
        
        for tweet_data in timeline_entries:
            tweet = json.loads(tweet_data)
            created_at = datetime.fromisoformat(tweet['created_at'])
            tweet_age_hours = (datetime.now() - created_at).total_seconds() / 3600
            
            if tweet_age_hours <= max_age_hours:
                tweets.append(tweet)
        
        return tweets
    
    def get_pull_fanout_tweets(self, celebrity_users, limit, max_age_hours):
        """
        Get recent tweets from celebrities (real-time pull)
        """
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        query = """
        SELECT t.*, u.username, u.display_name, u.profile_image_url
        FROM tweets t
        JOIN users u ON t.user_id = u.user_id
        WHERE t.user_id IN %s
        AND t.created_at >= %s
        AND t.is_deleted = FALSE
        ORDER BY t.created_at DESC
        LIMIT %s
        """
        
        return self.db.execute(query, (celebrity_users, cutoff_time, limit * 2))
    
    def merge_and_rank_tweets(self, tweets, user_id, limit):
        """
        Merge tweets from different sources and apply ranking
        """
        # Remove duplicates
        unique_tweets = self.deduplicate_tweets(tweets)
        
        # Apply ML ranking model
        ranked_tweets = self.apply_ranking_model(unique_tweets, user_id)
        
        return ranked_tweets[:limit]
    
    def apply_ranking_model(self, tweets, user_id):
        """
        Apply machine learning ranking model to sort tweets
        """
        user_profile = self.get_user_engagement_profile(user_id)
        ranked_tweets = []
        
        for tweet in tweets:
            # Extract features for ranking
            features = self.extract_tweet_features(tweet, user_id, user_profile)
            
            # Predict engagement probability
            engagement_score = self.ml_model.predict_engagement(features)
            
            # Apply business rules
            final_score = self.apply_ranking_adjustments(
                engagement_score, tweet, user_id
            )
            
            ranked_tweets.append({
                'tweet': tweet,
                'score': final_score
            })
        
        # Sort by score
        ranked_tweets.sort(key=lambda x: x['score'], reverse=True)
        
        return [item['tweet'] for item in ranked_tweets]
    
    def extract_tweet_features(self, tweet, user_id, user_profile):
        """
        Extract features for ML ranking model
        """
        features = {
            # Content features
            'tweet_length': len(tweet['content']),
            'has_media': bool(tweet.get('media_urls')),
            'has_hashtags': bool(tweet.get('hashtags')),
            'has_mentions': bool(tweet.get('mentions')),
            'has_urls': self.has_urls(tweet['content']),
            
            # Author features
            'author_follower_count': tweet['author_follower_count'],
            'author_verification': tweet['author_is_verified'],
            'author_relationship': self.get_relationship_strength(user_id, tweet['user_id']),
            
            # Engagement features
            'like_count': tweet['like_count'],
            'retweet_count': tweet['retweet_count'],
            'reply_count': tweet['reply_count'],
            'engagement_velocity': self.calculate_engagement_velocity(tweet),
            
            # Temporal features
            'tweet_age_minutes': (datetime.now() - tweet['created_at']).seconds / 60,
            'posting_hour': tweet['created_at'].hour,
            'is_weekend': tweet['created_at'].weekday() >= 5,
            
            # User affinity features
            'topic_affinity': self.calculate_topic_affinity(tweet, user_profile),
            'author_interaction_history': self.get_interaction_history(user_id, tweet['user_id']),
            'similar_tweet_engagement': self.get_similar_tweet_engagement(tweet, user_id),
        }
        
        return features
```

### Real-time Fanout Algorithm
```python
class TwitterFanoutService:
    def __init__(self):
        self.cache = Redis()
        self.queue = MessageQueue()
        self.celebrity_threshold = 1000000  # 1M followers
        
    def fanout_tweet(self, tweet_id, author_id):
        """
        Fanout tweet to followers using appropriate strategy
        """
        author_stats = self.get_author_stats(author_id)
        follower_count = author_stats['follower_count']
        
        if follower_count >= self.celebrity_threshold:
            # Celebrity user - use pull model
            self.handle_celebrity_fanout(tweet_id, author_id)
        else:
            # Regular user - use push model
            self.handle_regular_fanout(tweet_id, author_id)
    
    def handle_regular_fanout(self, tweet_id, author_id):
        """
        Push fanout for regular users with manageable follower counts
        """
        # Get all followers
        followers = self.get_all_followers(author_id)
        
        # Batch followers for parallel processing
        batch_size = 1000
        follower_batches = [
            followers[i:i + batch_size] 
            for i in range(0, len(followers), batch_size)
        ]
        
        # Process batches in parallel
        for batch in follower_batches:
            self.queue.publish('fanout_batch', {
                'tweet_id': tweet_id,
                'author_id': author_id,
                'followers': batch,
                'fanout_type': 'push'
            })
    
    def handle_celebrity_fanout(self, tweet_id, author_id):
        """
        Pull fanout for celebrities - just update their tweet list
        """
        # Add tweet to celebrity's tweet list
        celebrity_tweets_key = f"celebrity_tweets:{author_id}"
        tweet_data = self.get_tweet_data(tweet_id)
        
        # Store in sorted set with timestamp score for ordering
        self.cache.zadd(
            celebrity_tweets_key,
            {json.dumps(tweet_data): tweet_data['created_at_timestamp']}
        )
        
        # Keep only recent tweets (last 24 hours)
        cutoff_timestamp = time.time() - (24 * 3600)
        self.cache.zremrangebyscore(celebrity_tweets_key, 0, cutoff_timestamp)
        
        # Notify real-time systems
        self.notify_real_time_systems(tweet_id, author_id, 'celebrity')
    
    def process_fanout_batch(self, batch_data):
        """
        Process a batch of followers for fanout
        """
        tweet_id = batch_data['tweet_id']
        author_id = batch_data['author_id']
        followers = batch_data['followers']
        
        tweet_data = self.get_tweet_data(tweet_id)
        
        # Pipeline Redis operations for efficiency
        pipe = self.cache.pipeline()
        
        for follower_id in followers:
            timeline_key = f"timeline:home:{follower_id}"
            
            # Add tweet to follower's timeline
            pipe.lpush(timeline_key, json.dumps(tweet_data))
            
            # Trim timeline to keep only recent tweets
            pipe.ltrim(timeline_key, 0, 800)  # Keep 800 recent tweets
            
            # Set expiration
            pipe.expire(timeline_key, 86400)  # 24 hours
        
        # Execute all operations
        pipe.execute()
        
        # Send real-time notifications to active users
        self.send_real_time_notifications(followers, tweet_data)
    
    def send_real_time_notifications(self, followers, tweet_data):
        """
        Send real-time notifications to active followers
        """
        # Get currently active followers (WebSocket connections)
        active_followers = self.get_active_followers(followers)
        
        for follower_id in active_followers:
            # Send WebSocket notification
            self.websocket_service.send_notification(follower_id, {
                'type': 'new_tweet',
                'tweet': tweet_data,
                'timestamp': time.time()
            })
```

### Trending Topics Algorithm
```python
class TwitterTrendingService:
    def __init__(self):
        self.cache = Redis()
        self.db = DatabaseManager()
        self.time_windows = [3600, 86400]  # 1 hour, 24 hours
        
    def calculate_trending_topics(self, region='global', limit=20):
        """
        Calculate trending topics using volume and velocity analysis
        """
        current_time = time.time()
        trending_topics = []
        
        # Get hashtag volumes for different time windows
        for hashtag_data in self.get_hashtag_activity(region):
            hashtag = hashtag_data['hashtag']
            
            # Calculate metrics for each time window
            volumes = {}
            velocities = {}
            
            for window in self.time_windows:
                window_start = current_time - window
                
                # Get tweet count in this window
                volumes[window] = self.get_hashtag_volume(
                    hashtag, window_start, current_time, region
                )
                
                # Calculate velocity (change rate)
                prev_window_start = window_start - window
                prev_volume = self.get_hashtag_volume(
                    hashtag, prev_window_start, window_start, region
                )
                
                if prev_volume > 0:
                    velocities[window] = (volumes[window] - prev_volume) / prev_volume
                else:
                    velocities[window] = float('inf') if volumes[window] > 0 else 0
            
            # Calculate trend score
            trend_score = self.calculate_trend_score(volumes, velocities)
            
            # Apply quality filters
            if self.passes_trending_filters(hashtag, volumes, trend_score):
                trending_topics.append({
                    'hashtag': hashtag,
                    'trend_score': trend_score,
                    'volume_1h': volumes[3600],
                    'volume_24h': volumes[86400],
                    'velocity_1h': velocities[3600],
                    'velocity_24h': velocities[86400]
                })
        
        # Sort by trend score and return top N
        trending_topics.sort(key=lambda x: x['trend_score'], reverse=True)
        
        return trending_topics[:limit]
    
    def calculate_trend_score(self, volumes, velocities):
        """
        Calculate trend score using volume and velocity
        """
        # Weighted combination of volume and velocity
        volume_weight = 0.3
        velocity_weight = 0.7
        
        # Normalize volumes (log scale to handle wide range)
        normalized_volume_1h = math.log10(max(volumes[3600], 1))
        normalized_volume_24h = math.log10(max(volumes[86400], 1))
        
        # Cap velocities to handle extreme values
        capped_velocity_1h = min(velocities[3600], 10.0)
        capped_velocity_24h = min(velocities[86400], 5.0)
        
        # Calculate composite score
        volume_score = (normalized_volume_1h * 0.7) + (normalized_volume_24h * 0.3)
        velocity_score = (capped_velocity_1h * 0.8) + (capped_velocity_24h * 0.2)
        
        trend_score = (volume_score * volume_weight) + (velocity_score * velocity_weight)
        
        return trend_score
    
    def passes_trending_filters(self, hashtag, volumes, trend_score):
        """
        Apply quality filters to trending topics
        """
        # Minimum volume threshold
        if volumes[3600] < 100:  # At least 100 tweets in last hour
            return False
        
        # Minimum trend score
        if trend_score < 1.0:
            return False
        
        # Content policy filters
        if self.is_blocked_hashtag(hashtag):
            return False
        
        # Spam/bot detection
        if self.is_likely_bot_hashtag(hashtag, volumes):
            return False
        
        return True
    
    def update_trending_cache(self, region='global'):
        """
        Update trending topics cache for real-time access
        """
        trending_topics = self.calculate_trending_topics(region)
        
        cache_key = f"trending:{region}"
        self.cache.setex(
            cache_key, 
            300,  # 5 minutes cache
            json.dumps(trending_topics)
        )
        
        # Update database for persistence
        self.store_trending_topics(trending_topics, region)
```

## ⚡ Performance Optimizations

### Caching Strategy
```python
class TwitterCacheManager:
    def __init__(self):
        self.l1_cache = {}  # Application memory
        self.l2_cache = Redis()  # Redis cluster
        self.l3_cache = Memcached()  # Memcached cluster
        
        self.cache_config = {
            'tweets': {'ttl': 3600, 'layer': 'l2'},
            'timelines': {'ttl': 300, 'layer': 'l2'},
            'user_profiles': {'ttl': 1800, 'layer': 'l2'},
            'trending': {'ttl': 300, 'layer': 'l2'},
            'search_results': {'ttl': 600, 'layer': 'l3'},
            'media_metadata': {'ttl': 7200, 'layer': 'l3'},
        }
    
    def get_multi_layer_cache(self, key, cache_type):
        """
        Multi-layer caching with fallback
        """
        config = self.cache_config.get(cache_type, {'ttl': 600, 'layer': 'l2'})
        
        # L1 Cache (application memory)
        if key in self.l1_cache:
            return self.l1_cache[key]
        
        # L2 Cache (Redis)
        if config['layer'] in ['l2', 'l3']:
            value = self.l2_cache.get(key)
            if value:
                # Promote to L1 for hot data
                self.l1_cache[key] = json.loads(value)
                return self.l1_cache[key]
        
        # L3 Cache (Memcached)
        if config['layer'] == 'l3':
            value = self.l3_cache.get(key)
            if value:
                # Promote to L2 and L1
                self.l2_cache.setex(key, config['ttl'], value)
                self.l1_cache[key] = json.loads(value)
                return self.l1_cache[key]
        
        return None
    
    def set_multi_layer_cache(self, key, value, cache_type):
        """
        Set value in appropriate cache layers
        """
        config = self.cache_config.get(cache_type, {'ttl': 600, 'layer': 'l2'})
        value_json = json.dumps(value, default=str)
        
        # Always cache in L1 for immediate access
        self.l1_cache[key] = value
        
        # Cache in Redis
        if config['layer'] in ['l2', 'l3']:
            self.l2_cache.setex(key, config['ttl'], value_json)
        
        # Cache in Memcached for less critical data
        if config['layer'] == 'l3':
            self.l3_cache.set(key, value_json, time=config['ttl'])
```

### Database Sharding Strategy
```python
class TwitterShardingManager:
    def __init__(self):
        self.tweet_shards = 64
        self.user_shards = 16
        self.timeline_shards = 32
        
    def get_tweet_shard(self, tweet_id):
        """
        Determine tweet shard based on tweet ID
        """
        # Use tweet ID for even distribution
        shard_id = tweet_id % self.tweet_shards
        return f"tweets_shard_{shard_id}"
    
    def get_user_shard(self, user_id):
        """
        Determine user shard based on user ID
        """
        shard_id = user_id % self.user_shards
        return f"users_shard_{shard_id}"
    
    def get_timeline_shard(self, user_id):
        """
        Determine timeline shard (co-located with user data)
        """
        shard_id = user_id % self.timeline_shards
        return f"timelines_shard_{shard_id}"
    
    def execute_cross_shard_query(self, query, shard_type, shard_keys):
        """
        Execute query across multiple shards in parallel
        """
        with ThreadPoolExecutor(max_workers=len(shard_keys)) as executor:
            futures = []
            
            for shard_key in shard_keys:
                shard_connection = self.get_shard_connection(shard_type, shard_key)
                future = executor.submit(shard_connection.execute, query)
                futures.append(future)
            
            # Collect results
            results = []
            for future in futures:
                try:
                    result = future.result(timeout=5.0)
                    results.extend(result)
                except Exception as e:
                    logging.error(f"Shard query failed: {e}")
            
            return results
```

## 🔒 Security & Content Moderation

### Content Moderation Pipeline
```python
class TwitterContentModerator:
    def __init__(self):
        self.ml_classifier = MLContentClassifier()
        self.spam_detector = SpamDetector()
        self.toxicity_analyzer = ToxicityAnalyzer()
        
    def moderate_tweet(self, tweet_content, user_id, media_urls=None):
        """
        Comprehensive content moderation pipeline
        """
        moderation_result = {
            'approved': True,
            'flags': [],
            'confidence_scores': {},
            'actions': []
        }
        
        # 1. Spam detection
        spam_score = self.spam_detector.analyze(tweet_content, user_id)
        moderation_result['confidence_scores']['spam'] = spam_score
        
        if spam_score > 0.8:
            moderation_result['approved'] = False
            moderation_result['flags'].append('spam')
            moderation_result['actions'].append('block')
        
        # 2. Toxicity analysis
        toxicity_score = self.toxicity_analyzer.analyze(tweet_content)
        moderation_result['confidence_scores']['toxicity'] = toxicity_score
        
        if toxicity_score > 0.7:
            moderation_result['approved'] = False
            moderation_result['flags'].append('toxic_content')
            moderation_result['actions'].append('review')
        
        # 3. Hate speech detection
        hate_speech_score = self.ml_classifier.classify_hate_speech(tweet_content)
        moderation_result['confidence_scores']['hate_speech'] = hate_speech_score
        
        if hate_speech_score > 0.6:
            moderation_result['approved'] = False
            moderation_result['flags'].append('hate_speech')
            moderation_result['actions'].append('block')
        
        # 4. Misinformation detection
        if self.contains_disputed_information(tweet_content):
            moderation_result['flags'].append('disputed_information')
            moderation_result['actions'].append('add_warning_label')
        
        # 5. Media content analysis
        if media_urls:
            media_moderation = self.moderate_media(media_urls)
            if not media_moderation['approved']:
                moderation_result['approved'] = False
                moderation_result['flags'].extend(media_moderation['flags'])
                moderation_result['actions'].extend(media_moderation['actions'])
        
        return moderation_result
    
    def moderate_media(self, media_urls):
        """
        Analyze media content for policy violations
        """
        moderation_result = {
            'approved': True,
            'flags': [],
            'actions': []
        }
        
        for media_url in media_urls:
            # Image/video analysis using ML models
            media_analysis = self.analyze_media_content(media_url)
            
            if media_analysis['contains_nudity'] > 0.8:
                moderation_result['approved'] = False
                moderation_result['flags'].append('adult_content')
                moderation_result['actions'].append('mark_sensitive')
            
            if media_analysis['contains_violence'] > 0.7:
                moderation_result['approved'] = False
                moderation_result['flags'].append('graphic_violence')
                moderation_result['actions'].append('block')
        
        return moderation_result
```

## 📊 Analytics & Monitoring

### Real-time Analytics
```python
class TwitterAnalytics:
    def __init__(self):
        self.metrics_client = MetricsClient()
        self.real_time_aggregator = RealTimeAggregator()
        
    def track_tweet_metrics(self, tweet_id, user_id, engagement_type):
        """
        Track tweet engagement in real-time
        """
        # Real-time counters
        self.metrics_client.increment(f'tweet.{engagement_type}', {
            'tweet_id': tweet_id,
            'user_id': user_id
        })
        
        # Update aggregated metrics
        self.real_time_aggregator.update_metric(
            f'tweet_engagement:{tweet_id}',
            engagement_type,
            1
        )
        
        # Update user metrics
        self.real_time_aggregator.update_metric(
            f'user_engagement:{user_id}',
            f'total_{engagement_type}s',
            1
        )
    
    def generate_trending_analytics(self):
        """
        Generate real-time trending analytics
        """
        analytics = {
            'top_hashtags': self.get_top_hashtags(hours=1, limit=20),
            'viral_tweets': self.get_viral_tweets(hours=6, min_engagement=1000),
            'engagement_velocity': self.calculate_platform_engagement_velocity(),
            'user_activity': self.get_user_activity_metrics(),
            'platform_health': self.calculate_platform_health_score()
        }
        
        return analytics
    
    def calculate_platform_health_score(self):
        """
        Calculate overall platform health score
        """
        metrics = {
            'api_latency': self.get_avg_api_latency(),
            'error_rate': self.get_error_rate(),
            'tweet_delivery_success': self.get_tweet_delivery_success_rate(),
            'user_satisfaction': self.get_user_satisfaction_score()
        }
        
        # Weighted health score
        health_score = (
            (100 - min(metrics['api_latency'], 100)) * 0.3 +
            (100 - metrics['error_rate']) * 0.3 +
            metrics['tweet_delivery_success'] * 0.2 +
            metrics['user_satisfaction'] * 0.2
        )
        
        return health_score
```

## 🚀 Deployment & Scaling

### Auto-scaling Configuration
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: twitter-services-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: twitter-timeline-service
  minReplicas: 20
  maxReplicas: 500
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 60
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 70
  - type: Pods
    pods:
      metric:
        name: requests_per_second
      target:
        type: AverageValue
        averageValue: "2000"
  - type: Pods
    pods:
      metric:
        name: timeline_generation_latency
      target:
        type: AverageValue
        averageValue: "100m"  # 100ms
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 30
      policies:
      - type: Percent
        value: 100
        periodSeconds: 30
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 20
        periodSeconds: 60
```

## 📈 Trade-offs & Design Decisions

### Timeline Generation Trade-offs

| Strategy | Pros | Cons | Best For |
|----------|------|------|----------|
| **Push (Fanout on Write)** | Fast reads, pre-computed | High write amplification, storage cost | Regular users (<1M followers) |
| **Pull (Fanout on Read)** | Storage efficient, real-time | Slow reads, compute intensive | Celebrities (>1M followers) |
| **Hybrid Approach** | Balanced performance | Complex implementation | Mixed user base |

### Consistency Trade-offs

| Component | Consistency Level | Rationale |
|-----------|------------------|-----------|
| **Tweet Creation** | Strong | Data integrity critical |
| **Timeline Delivery** | Eventual | Performance over consistency |
| **Follower Counts** | Eventual | Approximation acceptable |
| **Direct Messages** | Strong | Privacy and ordering critical |

### Caching Strategy Trade-offs

| Cache Type | TTL | Trade-off |
|------------|-----|-----------|
| **User Timelines** | 5 minutes | Fresh content vs performance |
| **Tweet Content** | 1 hour | Immutable content, safe to cache |
| **Trending Topics** | 5 minutes | Real-time trends vs compute cost |
| **User Profiles** | 30 minutes | Profile changes vs read performance |

## 🎯 Success Metrics

### Performance Metrics
- **Tweet Post Latency**: <100ms for 95% of requests
- **Timeline Load Time**: <200ms for home timeline
- **Search Response Time**: <300ms for text search
- **Real-time Delivery**: <1s for tweet propagation

### Scale Metrics
- **Daily Active Users**: 200M+ target
- **Tweets per Second**: 4,630 average, 20,000+ peak
- **Timeline Requests**: 60B+ daily
- **Search Queries**: 2B+ daily

### Reliability Metrics
- **System Uptime**: 99.99% availability
- **Data Durability**: 99.999999999% (11 9's)
- **Tweet Delivery Success**: 99.9%
- **Real-time Message Delivery**: 99.5%

## 🎯 Interview Questions & Answers

### Q: Fan-out on write vs fan-out on read for the home timeline: when would you pick each?
**Answer:** Use fan-out on write for typical accounts in a read-heavy feed, and fan-out on read for accounts with very large followings; most large designs combine the two. Fan-out on write pushes each new tweet ID into every follower's cached timeline when it is posted, so a timeline read is one cheap cache lookup, but a single tweet can cost millions of writes. Fan-out on read builds the timeline at request time by fetching recent tweets from every followed account and merging them, which saves writes and storage but makes each read slower and more expensive.

### Q: What is the celebrity problem, and how does a hybrid timeline solve it?
**Answer:** The celebrity problem is the write amplification that fan-out on write causes when an account with millions of followers posts: one tweet becomes millions of timeline writes, which delays delivery and creates load spikes. A hybrid design fans out tweets from ordinary accounts at write time but skips fan-out for accounts above a follower threshold. When a user opens the timeline, the service pulls recent tweets from the few large accounts they follow and merges them with the precomputed list. The threshold is a tunable trade-off between write cost and read latency.

### Q: What should the timeline cache store, and why?
**Answer:** A common design stores only tweet IDs, often with the author ID, in a capped per-user list in an in-memory store such as Redis, not full tweet bodies. Tweet text, engagement counts and user profiles live in their own caches, so an edit, a delete or a like-count change updates one record instead of millions of timeline copies, and memory use stays small. Lists are capped at a few hundred entries because few users scroll further; older pages fall back to the database. Timelines of inactive users can expire and be rebuilt when they next log in.

### Q: How are trending topics computed?
**Answer:** Trending topics are terms whose usage is growing unusually fast compared with their own recent baseline, not simply the most-used terms; otherwise evergreen tags would always top the list. A stream processor reads the tweet event stream, counts hashtags and phrases per region in sliding time windows, and scores each term on volume and growth, for example the last hour against earlier hours. Filters then remove spam, bot-driven bursts and blocked terms, and the top terms per region are cached and refreshed every few minutes. At high volume, approximate counters such as a count-min sketch keep memory bounded.

### Q: How would you design the post-tweet path so it returns quickly and still reaches followers within seconds?
**Answer framework:**

1. **Synchronous part:** validate the tweet, assign a time-sortable ID (for example a Snowflake-style ID of timestamp, worker ID and sequence), write it durably to the tweet store, and return success to the author.
2. **Publish an event:** put a "tweet created" event on a durable log such as Kafka so every later step runs asynchronously and can be retried.
3. **Fan-out workers:** read the author's followers in batches and append the tweet ID to each follower's cached timeline, skipping accounts above the celebrity threshold.
4. **Real-time push:** send the tweet over open WebSocket or push connections to followers who are online.
5. **Other consumers:** the same event feeds search indexing, trending counters, notifications and moderation.
6. **Trade-off:** followers see the tweet after a short delay (eventual consistency), so insert it into the author's own timeline at once to give read-your-writes.

### Q: How would you estimate traffic and storage for a Twitter-like service?
**Answer framework:**

1. **State assumptions:** for example 200M daily active users, 2 tweets per user per day, 200 followers on average, 50 timeline loads per user per day, and 30% of tweets carrying a 2 MB media file. These are interview assumptions, not real company figures.
2. **Write rate:** 200M × 2 = 400M tweets a day; divided by about 86,400 seconds that is roughly 4,600 tweets per second, and a peak of 3–5× the average gives roughly 15,000–25,000 per second.
3. **Fan-out load:** 400M tweets × 200 followers = 80B timeline inserts a day, close to 1M per second, which shows why fan-out workers and the timeline cache are the hardest parts to scale.
4. **Read rate:** 200M × 50 = 10B timeline reads a day, about 115,000 per second, so reads outnumber tweet writes by roughly 25 to 1.
5. **Storage:** at about 1 KB per tweet with metadata, text adds about 400 GB a day, while media adds 400M × 30% × 2 MB = 240 TB a day, so media dominates and belongs in object storage behind a CDN. Multiply by the replication factor and retention period for the total.

---

This Twitter system design demonstrates how to build a real-time microblogging platform that can handle massive scale while maintaining sub-second response times and near-perfect availability. The architecture emphasizes real-time content distribution, intelligent caching, and efficient timeline generation algorithms.
